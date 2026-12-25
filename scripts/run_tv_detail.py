import time
from src.services.tv_detail import TvDetailService

def crawl_tv_detail(service: TvDetailService):
    print("开始抓取豆瓣电视详情")
    service.run()
    print("豆瓣电视详情抓取完成")

def main():
    service = TvDetailService()
    while True:
        try:
            crawl_tv_detail(service)
        except KeyboardInterrupt:
            print("停止豆瓣电视详情抓取")
            break

        time.sleep(600)

if __name__ == '__main__':
    main()
