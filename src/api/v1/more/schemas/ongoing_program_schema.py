from src.core.commons.camel_case_model import CamelCaseModel


class OngoingProgramDetail(CamelCaseModel):
    protocol_name: str
    protocol_subname: str
    program_duration: str
    days_since_surgery: str
    start_date: str
    end_date: str
    recovery_part: str
    status: str
    provided_channel: str
