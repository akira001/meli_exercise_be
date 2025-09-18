import logging

import firebase_admin
from firebase_admin import credentials, messaging
from firebase_admin.exceptions import FirebaseError

from src.core.configs import settings

logger = logging.getLogger(__name__)


def initialize_firebase():
    cred = credentials.Certificate(settings.FIREBASE_CERTIFICATE)
    firebase_admin.initialize_app(cred)


def send_to_token(token, title, body, data=None):
    message = messaging.Message(
        notification=messaging.Notification(title=title, body=body),
        data=data,
        token=token,
    )

    response = messaging.send(message)
    return response


def send_multicast(tokens, title, body, data=None):
    message = messaging.MulticastMessage(
        notification=messaging.Notification(title=title, body=body),
        data=data,
        tokens=tokens,
    )

    response = messaging.send_each_for_multicast(message)
    return response


def send_to_topic(topic, title, body, data=None):
    message = messaging.Message(
        notification=messaging.Notification(title=title, body=body),
        data=data,
        topic=topic,
    )

    response = messaging.send(message)
    return response


def send_fcm_message(token, title, body, data=None):
    message = messaging.Message(
        notification=messaging.Notification(title=title, body=body),
        data=data,
        token=token,
    )

    try:
        response = messaging.send(message)
        logger.info("FCM send successfully: %s", response)
        return response
    except FirebaseError as e:
        logger.error("FCM send failed: %s", str(e), exc_info=True)
        return None
