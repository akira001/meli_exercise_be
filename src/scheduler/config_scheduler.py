from apscheduler.executors.pool import ThreadPoolExecutor
from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from pytz import timezone

from src.core.configs import settings

from .tasks import daily_job_loader, daily_workout_checking, one_time_job


class Scheduler:

    __scheduler = BackgroundScheduler()
    __timezone = timezone("Asia/Seoul")

    def __init__(self, job_stores, executors, job_defaults, tz):
        self.__timezone = tz
        self.__scheduler.configure(jobstores=job_stores, executors=executors, job_defaults=job_defaults, timezone=self.__timezone)

    def get_scheduler(self):
        return self.__scheduler

    def get_tz(self):
        return self.__timezone

    def start(self):
        self.__scheduler.start()
        self.__initial_jobs()

    def shutdown(self):
        self.__scheduler.shutdown(wait=False)

    def add_job(self, func, run_date, job_id, replace_existing=True):

        if self.__check_valid_state(job_id):
            return

        self.__scheduler.add_job(
            func, trigger="date", run_date=self.__timezone.localize(run_date), id=job_id, replace_existing=replace_existing
        )

    def remove_job(self, job_id):
        if self.__check_valid_state(job_id):
            self.__scheduler.remove_job(job_id)

    def reschedule_job(self, job_id, run_date, args):
        if self.__check_valid_state(job_id):
            if args:
                self.__scheduler.modify_job(job_id, next_run_time=self.__timezone.localize(run_date), args=args)
            else:
                self.__scheduler.modify_job(job_id, next_run_time=self.__timezone.localize(run_date))

    def __check_valid_state(self, job_id):
        job = self.__scheduler.get_job(job_id)
        return job and job.next_run_time is not None

    def __midnight_job_loader(self):
        jobs_config = daily_job_loader(self.__timezone)

        for job in jobs_config:
            self.__scheduler.add_job(
                one_time_job, trigger="date", run_date=self.__timezone.localize(job.posting_start_at), id=job.uuid, args=[job]
            )

    def update_job_schedule(self, job_id, new_run_date, args):
        if new_run_date.tzinfo is None:
            localized_run_date = self.__timezone.localize(new_run_date)
        else:
            localized_run_date = new_run_date.astimezone(self.__timezone)

        existing_job = self.__scheduler.get_job(job_id)
        if existing_job:
            self.reschedule_job(job_id, new_run_date, args)
        else:
            self.__scheduler.add_job(one_time_job, trigger="date", run_date=localized_run_date, id=job_id, args=args)

    def __initial_jobs(self):

        self.__scheduler.add_job(
            self.__midnight_job_loader,
            trigger=CronTrigger(hour=0, minute=0, timezone=self.__timezone),
            id="daily_job_loader",
            replace_existing=True,
        )

        self.__scheduler.add_job(
            daily_workout_checking,
            trigger=CronTrigger(hour=20, minute=0, timezone=self.__timezone),
            # trigger="interval",
            seconds=30,
            id="workout_checking_job",
            replace_existing=True,
            args=[self.__timezone],
        )


scheduler = Scheduler(
    {"default": SQLAlchemyJobStore(url=str(settings.SQLALCHEMY_DATABASE_URI))},
    {
        "default": ThreadPoolExecutor(20),
    },
    {"coalesce": True, "misfire_grace_time": 30, "max_instances": 1},
    tz=timezone("Asia/Seoul"),
)
