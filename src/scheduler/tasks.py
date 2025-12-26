import uuid as uuid_pkg
from datetime import datetime, timezone

from sqlalchemy import delete, func, select, text
from sqlalchemy.orm import Session

from src.core.database import get_db_session
from src.core.enums.enums import (
    ContentType,
    JobType,
    NoticeDisplayStatus,
    NoticeType,
    Role,
    UserNotificationStatus,
)
from src.core.models.models import NoticeModel, UserDeviceModel, UserNotificationModel
from src.core.utils.function_utils import remove_all_tags
from src.scheduler.config_firebase import send_fcm_message


def daily_job_loader(tz):

    db: Session = get_db_session()
    jobs_config = (
        db.query(NoticeModel).filter(func.timezone("Asia/Seoul", NoticeModel.posting_start_at) >= datetime.now(tz)),
        NoticeModel.status == NoticeDisplayStatus.PENDING.name,
    )

    return jobs_config


def daily_workout_checking(tz):
    db = get_db_session()

    current_date_time = datetime.now(timezone.utc)

    red_lag_users = db.execute(
        text(
            """
            select
                 u.id as user_id
                 , ut.tenant_id
                 , ut.role_id
                 , ud.device_token
            from users u
            join user_tenants ut
                on u.id = ut.user_id
            left join (select * from workouts where created_at between :start_time and :end_time) w
            on w.user_id = u.id
            and w.tenant_id = ut.tenant_id
            left join user_devices ud
                on ud.user_id = ut.user_id
                and ud.tenant_id = ut.tenant_id
            where u.deleted_at is null
                and u.is_active is true
                and ut.role_id in (:roles)
                and (w.is_done = false or w.is_done is null)
                and ud.device_token is not null
                group by u.id
                 , ut.tenant_id
                 , ut.role_id
                 , ud.device_token
            """
        ),
        {
            "roles": (Role.USER_PLAYER.value[0]),
            "start_time": current_date_time.replace(hour=0, minute=0, second=0, microsecond=0),
            "end_time": current_date_time.replace(hour=20, minute=0, second=0, microsecond=0),
        },
    ).fetchall()

    job_type = JobType.WORKOUT_EXERCISE
    job_title = job_type.value[0]
    job_content = job_type.value[1]

    users_model = []
    for i, user in enumerate(red_lag_users):
        current_time_user_noti = datetime.now(timezone.utc)
        user_uuid = str(uuid_pkg.uuid4())
        user_noti = UserNotificationModel(
            uuid=user_uuid,
            user_id=user.user_id,
            tenant_id=user.tenant_id,
            notice_uuid=None,
            notice_type=job_type.name,
            title=job_title,
            content=job_content,
            content_type=ContentType.TEXT,
            status_user=UserNotificationStatus.UNREAD.name,
            status_fcm=True,
            created_at=current_time_user_noti,
            updated_at=current_time_user_noti,
        )

        if user.device_token:
            response = send_fcm_message(
                user.device_token, job_title, job_content, data={"type": job_type.name, "id": user_uuid}, db=db
            )
            if not response:
                user_noti.status_fcm = False
            else:
                user_noti.status_fcm = True
                user_noti.push_sent_at = current_time_user_noti

        users_model.append(user_noti)

    db.add_all(users_model)
    db.commit()
    db.close()


def one_time_job(job):
    db = get_db_session()

    available_users = __get_available_users(db)

    job.status = NoticeDisplayStatus.DISPLAY
    db.add(job)

    content = remove_all_tags(job.content)

    for user in available_users:
        current_time = datetime.now(timezone.utc)
        user_uuid = str(uuid_pkg.uuid4())
        user_noti = UserNotificationModel(
            uuid=user_uuid,
            user_id=user.user_id,
            tenant_id=user.tenant_id,
            notice_uuid=job.uuid,
            status_user=UserNotificationStatus.UNREAD.name,
            status_fcm=False,
            created_at=current_time,
            updated_at=current_time,
        )

        if job.is_pushed and user.device_token:
            user_noti.push_sent_at = datetime.now(timezone.utc)

            response = send_fcm_message(
                user.device_token,
                job.title,
                content,
                data={"type": job.type, "id": user_uuid},
                db=db,
            )

            if not response:
                user_noti.status_fcm = False
            else:
                user_noti.status_fcm = True
                user_noti.push_sent_at = current_time

        db.add(user_noti)

    db.commit()
    db.close()


def __get_available_users(db):
    return db.execute(
        text(
            """
        select
             u.id as user_id
             , ut.tenant_id
             , ut.role_id
             , ud.device_token
        from users u
        join user_tenants ut
            on u.id = ut.user_id
        left join user_devices ud
            on ud.user_id = ut.user_id
            and ud.tenant_id = ut.tenant_id
        where u.deleted_at is null
            and  u.is_active is true
            and ut.role_id in (:roles)
        """
        ),
        {
            "roles": (Role.USER_PLAYER.value[0]),
        },
    ).fetchall()


def send_job_now(job, db: Session):

    db.execute(delete(UserNotificationModel).where(UserNotificationModel.notice_uuid == job.uuid))
    job.status = NoticeDisplayStatus.DISPLAY
    db.add(job)

    content = remove_all_tags(job.content)
    available_users = __get_available_users(db)

    for user in available_users:
        current_time = datetime.now(timezone.utc)
        user_uuid = str(uuid_pkg.uuid4())
        user_noti = UserNotificationModel(
            uuid=user_uuid,
            user_id=user.user_id,
            tenant_id=user.tenant_id,
            notice_uuid=job.uuid,
            status_user=UserNotificationStatus.UNREAD.name,
            status_fcm=False,
            created_at=current_time,
            updated_at=current_time,
        )

        if job.is_pushed and user.device_token:
            user_noti.push_sent_at = datetime.now(timezone.utc)
            response = send_fcm_message(
                user.device_token,
                job.title,
                content,
                data={"type": job.type, "id": user_uuid},
                db=db,
            )

            if not response:
                user_noti.status_fcm = False
            else:
                user_noti.status_fcm = True
                user_noti.push_sent_at = current_time

        db.add(user_noti)


def step_job(user_id, tenant_id, title, content):
    db = get_db_session()

    user_devices = (
        db.execute(
            select(UserDeviceModel)
            .where(
                UserDeviceModel.user_id == user_id,
                UserDeviceModel.tenant_id == tenant_id,
                UserDeviceModel.device_token.is_not(None),
            )
            .order_by(UserDeviceModel.created_at.desc())
        )
        .scalars()
        .all()
    )

    job_title = title
    job_content = content
    job_type = NoticeType.WORKOUT_STEPS.name

    current_time = datetime.now(timezone.utc)
    user_uuid = str(uuid_pkg.uuid4())
    user_noti = UserNotificationModel(
        uuid=user_uuid,
        user_id=user_id,
        tenant_id=tenant_id,
        notice_uuid=None,
        notice_type=job_type,
        title=job_title,
        content=job_content,
        content_type=ContentType.TEXT,
        status_user=UserNotificationStatus.UNREAD.name,
        created_at=current_time,
        updated_at=current_time,
    )

    for user_device in user_devices:
        response = send_fcm_message(
            user_device.device_token, job_title, job_content, data={"type": job_type, "id": user_uuid}, db=db
        )
        if not response:
            user_noti.status_fcm = False
        else:
            user_noti.status_fcm = True
            user_noti.push_sent_at = current_time

    db.add(user_noti)
    db.commit()
    db.close()


def send_inquiry(user_id, tenant_id, title, content, id_inquiry):
    db = get_db_session()

    user_devices = (
        db.execute(
            select(UserDeviceModel)
            .where(
                UserDeviceModel.user_id == user_id,
                UserDeviceModel.tenant_id == tenant_id,
                UserDeviceModel.device_token.is_not(None),
            )
            .order_by(UserDeviceModel.created_at.desc())
        )
        .scalars()
        .all()
    )

    job_title = title
    job_content = content
    job_type = NoticeType.INQUIRY.name

    for user_device in user_devices:
        send_fcm_message(user_device.device_token, job_title, job_content, data={"type": job_type, "id": id_inquiry}, db=db)

    db.close()
