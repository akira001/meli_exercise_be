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
from src.scheduler.config_firebase import send_fcm_message, send_multicast


def daily_job_loader(tz):

    db: Session = get_db_session()
    jobs_config = db.query(NoticeModel).filter(func.timezone("Asia/Seoul", NoticeModel.posting_start_at) >= datetime.now(tz))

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

    user_tokens = {}
    users_model = []
    for i, user in enumerate(red_lag_users):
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
            push_sent_at=datetime.now(timezone.utc),
            status_fcm=True,
            created_at=current_date_time,
            updated_at=current_date_time,
        )

        if user.device_token:
            user_tokens[user.device_token] = i

        users_model.append(user_noti)

    response = send_multicast(list(user_tokens.keys()), job_title, job_content, data={"type": job_type.name})

    if response.failure_count > 0:
        for idx, resp in enumerate(response.responses):
            if not resp.success:
                index = user_tokens.get(idx, None)
                if index:
                    fail_user_noti = users_model[index]
                    fail_user_noti.status_fcm = False

    db.add_all(users_model)
    db.commit()


def one_time_job(job):
    db = get_db_session()

    available_users = __get_available_users(db)

    job.status = NoticeDisplayStatus.DISPLAY
    job.is_pushed = True

    for user in available_users:
        current_time = datetime.now(timezone.utc)
        user_uuid = str(uuid_pkg.uuid4())
        user_noti = UserNotificationModel(
            uuid=user_uuid,
            user_id=user.user_id,
            tenant_id=user.tenant_id,
            notice_uuid=job.uuid,
            notice_type=job.type,
            title=job.title,
            content=job.content,
            content_type=job.content_type,
            status_user=UserNotificationStatus.UNREAD.name,
            status_fcm=False,
            created_at=current_time,
            updated_at=current_time,
        )

        if job.is_pushed and user.device_token:
            user_noti.push_sent_at = datetime.now(timezone.utc)
            body = job.content.split(".", 1)[0] + "." if "." in job.content else job.content
            response = send_fcm_message(user.device_token, job.title, body, data={"type": job.type, "id": user_uuid})

            if not response:
                user_noti.status_fcm = False
            else:
                user_noti.status_fcm = True
                user_noti.push_sent_at = current_time

        db.add(user_noti)

    db.commit()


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


def send_job_now(job):
    db = get_db_session()

    db.execute(delete(UserNotificationModel).where(UserNotificationModel.notice_uuid == job.uuid))
    job.status = NoticeDisplayStatus.DISPLAY
    job.is_pushed = True

    available_users = __get_available_users(db)

    for user in available_users:
        current_time = datetime.now(timezone.utc)
        user_uuid = str(uuid_pkg.uuid4())
        user_noti = UserNotificationModel(
            uuid=user_uuid,
            user_id=user.user_id,
            tenant_id=user.tenant_id,
            notice_uuid=job.uuid,
            notice_type=job.type,
            title=job.title,
            content=job.content,
            content_type=job.content_type,
            status_user=UserNotificationStatus.UNREAD.name,
            status_fcm=False,
            created_at=current_time,
            updated_at=current_time,
        )

        if job.is_pushed and user.device_token:
            user_noti.push_sent_at = datetime.now(timezone.utc)
            body = job.content.split(".", 1)[0] + "." if "." in job.content else job.content
            response = send_fcm_message(user.device_token, job.title, body, data={"type": job.type, "id": user_uuid})

            if not response:
                user_noti.status_fcm = False
            else:
                user_noti.status_fcm = True
                user_noti.push_sent_at = current_time

        db.add(user_noti)

    db.commit()


def step_job(user_id, tenant_id, title, content):
    db = get_db_session()

    user_device = db.execute(
        select(UserDeviceModel)
        .where(
            UserDeviceModel.user_id == user_id, UserDeviceModel.tenant_id == tenant_id, UserDeviceModel.device_token.is_not(None)
        )
        .order_by(UserDeviceModel.created_at.desc())
    ).scalar_one_or_none()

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
        push_sent_at=datetime.now(timezone.utc),
        status_fcm=True,
        created_at=current_time,
        updated_at=current_time,
    )

    if user_device:
        response = send_fcm_message(user_device.device_token, job_title, job_content, data={"type": job_type, "id": user_uuid})
        if not response:
            user_noti.status_fcm = False

    db.add(user_noti)
    db.commit()
