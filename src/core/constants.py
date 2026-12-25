class MovieType:
    """电影类型常量（对应 movies.type 字段）。"""

    MOVIE = 1
    TV = 2

    # 豆瓣接口返回的字符串类型 -> 数值类型
    _STRING_TO_VALUE = {
        "movie": MOVIE,
        "tv": TV,
    }

    @classmethod
    def from_string(cls, value: str) -> int:
        """将豆瓣返回的字符串类型（'movie'/'tv'）转成数值，未知值默认 MOVIE。"""
        return cls._STRING_TO_VALUE.get(value, cls.MOVIE)


class CrawlTaskStatus:
    """爬虫任务执行状态（对应 crawl_task_log.status 字段）。"""

    SUCCESS = 0   # 成功
    FAILED = 1    # 失败
    PARTIAL = 2   # 部分成功
