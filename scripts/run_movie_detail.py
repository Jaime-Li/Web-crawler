import time
from src.services.movie_detail import MovieDetailService

def crawl_movie_detail(service: MovieDetailService):
    print("开始抓取豆瓣电影详情")
    service.run()
    print("豆瓣电影详情抓取完毕")

def main():
    service = MovieDetailService()

    while True:
        try:
            crawl_movie_detail(service)
        except KeyboardInterrupt:
            print("停止豆瓣电影详情抓取")
            break

        time.sleep(600)

if __name__ == '__main__':
    main()
