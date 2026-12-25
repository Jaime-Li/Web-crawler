import time
from src.services.recent_hot_tvs import RecentHotTvsService


def crawl_recent_hot_tvs(service: RecentHotTvsService):
    print(f"开始抓取豆瓣最近热门电视剧列表")
    service.run()
    print(f"豆瓣最近热门电视剧列表抓取完成")

def main():
    service = RecentHotTvsService()

    while True:
        try:
            crawl_recent_hot_tvs(service)
        except KeyboardInterrupt:
            print("停止豆瓣最近热门电影抓取")
            break

        time.sleep(1800)

if __name__ == "__main__":
    main()
