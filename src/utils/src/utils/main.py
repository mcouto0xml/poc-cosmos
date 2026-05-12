import jwt

def generate():
    token = jwt.encode({
                        "NEXT_URL_2": "http://micro3:8004/action",
                        }, 
                        "supersecret", 
                        algorithm="HS256"
                    )
    print(token)

if __name__ == "__main__":
    generate()