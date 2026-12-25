import time
from src.services.recent_hot_movies import RecentHotMoviesService
from src.sdk.common.notification import notify_on_error


# @notify_on_error(title="crawl_recent_hot_movies_error")
def crawl_recent_hot_movies(service: RecentHotMoviesService):
    print(f"开始抓取豆瓣最近热门电影列表")
    service.run()
    print(f"豆瓣最近热门电影列表抓取完成")

def main():
    service = RecentHotMoviesService()

    while True:
        try:
            crawl_recent_hot_movies(service)
        except KeyboardInterrupt:
            print("停止豆瓣最近热门电影抓取")
            break

        time.sleep(1800)

if __name__ == "__main__":
    main()