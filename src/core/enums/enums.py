from enum import Enum


class Role(Enum):
    USER = "USER"


class Action(Enum):
    CREATE = "CREATE"
    READ = "READ"
    UPDATE = "UPDATE"
    DELETE = "DELETE"


class Gender(Enum):
    MALE = "M"
    FEMALE = "F"


class Feature(Enum):
    BASIC_INFORMATION = "BASIC_INFORMATION"
    WORKOUT = "WORKOUT"
