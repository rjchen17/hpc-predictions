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

    def __init__(self):
        self.partitions = []  # intialize via scontrol...
        pass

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
