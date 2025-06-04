from sqlalchemy.types import TypeDecorator, String

class StringListType(TypeDecorator):
    impl = String

    def process_bind_param(self, value, dialect):
        if value is None:
            return ""
        return ",".join(value)

    def process_result_value(self, value, dialect):
        if not value:
            return []
        return value.split(",")
