from django.utils import timezone
from ..domains import ClockDomain
from ..repositories import ClockRepository


class ClockEntry:
    clock_repository = ClockRepository()

    @classmethod
    def create_clock_entry(cls, user, cleaned_data, channel: str):
        """
        日付・時刻の入力がなければサーバーの時刻で記録し、入力があれば申告として記録する。
        いずれの場合も、記録した時刻 [recorded_at] にはサーバーの時刻を残す。
        """
        recorded_at = timezone.now()
        date_stamp = cleaned_data.get("date_stamp")
        time_stamp = cleaned_data.get("time_stamp")

        if date_stamp is None and time_stamp is None:
            local_now = timezone.localtime(recorded_at)
            date_stamp = local_now.date()
            time_stamp = local_now.time().replace(microsecond=0)
            source = "server"
        else:
            source = "declared"

        clock_entry = ClockDomain(
            user=user,
            date_stamp=date_stamp,
            time_stamp=time_stamp,
            clock=cleaned_data["clock"],
            break_time=cleaned_data["break_time"],
            location=cleaned_data["location"],
            recorded_at=recorded_at,
            channel=cls.clock_repository.channel_codes()[channel],
            source=cls.clock_repository.source_codes()[source],
        )
        cls.clock_repository.save(clock_entry)

    @classmethod
    def clock_codes(cls) -> dict:
        return cls.clock_repository.clock_codes()

    @classmethod
    def has_in_record(cls, user, date) -> bool:
        """
        指定日にIN打刻が存在するかを判定する
        """
        return cls.clock_repository.get_clock(user, date).get("in_clock") is not None

    @classmethod
    def get_in_breaktime_and_location(cls, user):
        in_record = cls.clock_repository.get_today_in_record(user)
        if in_record:
            return in_record.break_time, in_record.location, True
        else:
            return None, None, False
