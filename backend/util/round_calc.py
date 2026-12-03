from datetime import datetime, timedelta


class RoundCalculate:
    """
    時刻の切り捨てや切り上げを行うユーティリティクラス
    """

    @classmethod
    def truncate_to_minutes(cls, dt: datetime) -> datetime:
        """
        分単位に切り捨てる
        """
        return dt.replace(second=0, microsecond=0)

    @classmethod
    def ceil_to_minutes(cls, dt: datetime) -> datetime:
        """
        分単位に切り上げる
        """
        truncated = cls.truncate_to_minutes(dt)
        if truncated == dt:
            return dt

        return truncated + timedelta(minutes=1)
