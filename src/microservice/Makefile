build-all:
	docker build -t micro1:1.0 . &
	docker build -t micro2:1.0 . &
	docker build -t micro3:1.0 . &
	docker build -t micro4:1.0 . &

build:
	docker build -t micro$(VERSION):1.0 --build-arg URL=http://localhost:800$(VERSION) .