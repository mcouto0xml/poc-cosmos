build-all:
	docker build -f microservice/Dockerfile.stable1 -t stable1:1.0 --build-arg URL=http://stable2:8000 ./microservice/
	docker build -f microservice/Dockerfile.stable2 -t stable2:1.0 --build-arg URL=http://stable3:8000 ./microservice/
	docker build -f microservice/Dockerfile.stable3 -t stable3:1.0 --build-arg URL=http://wall:8000 ./microservice/
	docker build -f microservice/Dockerfile.feat2 -t feat2:1.0 --build-arg URL=http://stable3:8000 ./microservice/
	docker build -f microservice/Dockerfile.feat3 -t feat3:1.0 --build-arg URL=http://wall:8000 ./microservice/
