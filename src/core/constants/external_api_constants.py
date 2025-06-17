WRS_ONE_MEDICS = "https://dev-wrs.onemedics.net/api"
WRS_ONE_MEDICS_VERSION = "/v1"
WRS_ONE_MEDICS_WORKOUT = "/workout/{id}"
WRS_ONE_MEDICS_WORKOUT_ROUTINE = "/workout/routine/{userUuid}"
WRS_ONE_MEDICS_WORKOUT_BODY_PART = "/workout/bodypart/{bodypartId}"
WRS_ONE_MEDICS_WORKOUT_BODY_PART_REGION = "/workout/bodypart/region/{region}"
WRS_ONE_MEDICS_WORKOUT_EQUIPMENT = "/workout/equipment/{equipmentId}"
WRS_ONE_MEDICS_CLOUDFRONT_MEDIA = "https://exercise.onemedics.net"
WRS_ONE_MEDICS_CLOUDFRONT_THUMB = (
    "https://s3.ap-northeast-2.amazonaws.com/meli-prod-pub.onemedics.net"
)
BODY_PART = "/bodypart"
BODY_PART_REGION = "/bodypart/region"
WORKOUT = "/workout"
SIGNED_COOKIES = "/media/signed-cookies"
SEND_SMS_API = "/sms"
EXTERNAL_API_HEADERS = {
    "Content-Type": "application/json; charset=UTF-8",
}
CLIENT_USER_API = "/client-user"
AUTH_HEADER_TOKEN = "Authorization: Bearer "
TREATMENT = "/treatment"
EQUIPMENT = "/equipment"
