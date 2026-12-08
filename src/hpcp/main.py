import subprocess
from dataclasses import dataclass
from datetime import timedelta


@dataclass
class Partition:
    name: str
    cpus: int
    mem: int
    gres: str | None = None


@dataclass
class JobInfo:
    id: str
    cpus: int
    mem: int
    gres: str
    wallTime: timedelta


class PartitionChooser:
    """Select a partition based on quickest available job runtime."""

    def __init__(self, partitions: list[Partition] | None = None, public_only=True):
        """Note that partitions is a list of Partition objects, not strings.

        Args:
        partitions: Partitions to choose from. Defaults to every partition
            that Slurm reports as up, queried with sinfo.
        public_only: When querying Slurm, keep only partitions open to
            everyone (AllowGroups, AllowAccounts and AllowQos all ALL).
            Ignored when partitions is given."""
        if partitions is None:
            partitions = PartitionChooser.query_partitions()
            if public_only:
                public = PartitionChooser.query_public_partition_names()
                partitions = [p for p in partitions if p.name in public]
        self.partitions = partitions

    @staticmethod
    def query_public_partition_names() -> set[str]:
        """Names of partitions with no group, account or QoS restriction."""
        output = subprocess.run(
            ["scontrol", "show", "partition", "--oneliner"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        return PartitionChooser.parse_public_partitions(output)

    @staticmethod
    def parse_public_partitions(output: str) -> set[str]:
        """Parse `scontrol show partition --oneliner` output into public partition names."""
        public = set()
        for line in output.splitlines():
            fields = dict(token.split("=", 1) for token in line.split() if "=" in token)
            if "PartitionName" not in fields:
                continue
            if all(
                fields.get(key) == "ALL"
                for key in ("AllowGroups", "AllowAccounts", "AllowQos")
            ):
                public.add(fields["PartitionName"])
        return public

    @staticmethod
    def query_partitions() -> list[Partition]:
        """Get every available ("up") partition from Slurm's sinfo.

        sinfo prints one line per group of identically configured nodes, so a
        partition with mixed hardware appears on several lines. Each partition
        is reduced to its largest node, the biggest job it could ever run.
        Memory is per node, in MB.
        """
        output = subprocess.run(
            ["sinfo", "--noheader", "--format=%R|%a|%c|%m|%G"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        return PartitionChooser.parse_sinfo(output)

    @staticmethod
    def parse_sinfo(output: str) -> list[Partition]:
        """Parse `sinfo --noheader --format=%R|%a|%c|%m|%G` output."""
        partitions: dict[str, Partition] = {}
        for line in output.splitlines():
            if not line.strip():
                continue
            name, avail, cpus, mem, gres = line.strip().split("|")
            if avail != "up":
                continue
            # sinfo appends "+" to node CPU and memory values that vary within a group
            cpus, mem = int(cpus.rstrip("+")), int(mem.rstrip("+"))
            gres = None if gres == "(null)" else gres
            if name not in partitions:
                partitions[name] = Partition(name, cpus, mem, gres)
                continue
            part = partitions[name]
            part.cpus = max(part.cpus, cpus)
            part.mem = max(part.mem, mem)
            if gres and gres not in (part.gres or "").split(","):
                part.gres = f"{part.gres},{gres}" if part.gres else gres
        return list(partitions.values())

    @staticmethod
    def predict_wait(self, job_info, partition, criterion) -> int:
        """Predict the job wait time on a given partition, in seconds.

        Args:
            job_info: Job details.
            partition: Partition to predict wait time from.
            criterion: Method of estimating job wait time."""

        return 1

    @staticmethod
    def paritionIsValid(job: JobInfo, partition: Partition):
        """Check whether a job *could* run on a partition."""
        if job.cpus > partition.cpus:
            return False
        if job.mem > partition.mem:
            return False
        if job.gres != partition.gres:  # TODO: Change GRES check
            return False
        return True

    def predict_all(self, job: JobInfo, criterion):
        """Provide a partition."""
        valid_partitions = [
            partition
            for partition in self.partitions
            if PartitionChooser.partitionIsValid(job, partition)
        ]

        waits = {
            partition: PartitionChooser.predict_wait(job, partition, criterion)
            for partition in valid_partitions
        }
