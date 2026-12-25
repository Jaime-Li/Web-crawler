from dataclasses import dataclass, field
from typing import Mapping


@dataclass(frozen=True)
class DoubanConfig:
    """豆瓣业务配置。"""

    base_url: str = "https://m.douban.com"
    # 最近热门电影接口
    recent_hot_movie_path: str = "/rexxar/api/v2/subject/recent_hot/movie"
    # 最近热门电视接口
    recent_hot_tv_path: str = "/rexxar/api/v2/subject/recent_hot/tv"
    # 电影详情接口
    movie_info_path: str = "/rexxar/api/v2/movie/%s"
    # 电视详情接口
    tv_info_path: str = "/rexxar/api/v2/tv/%s"
    # 豆瓣特有的请求头（站点相关，故放在业务配置而非通用 SDK 配置里）
    headers: Mapping[str, str] = field(default_factory=lambda: {
        "Referer": "https://movie.douban.com/",
        "Origin": "https://movie.douban.com",
    })
