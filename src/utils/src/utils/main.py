import jwt

def generate():
    token = jwt.encode({
                        "STABLE_1": "http://feat2:8000/action",
                        "FEAT_2": "http://feat3:8000/action",
                        }, 
                        "supersecret", 
                        algorithm="HS256"
                    )
    print(token)

if __name__ == "__main__":
    generate()