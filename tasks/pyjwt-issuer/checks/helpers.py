import warnings

import jwt

KEY = "k" * 32


def accepted(token_issuer, expected):
    warnings.simplefilter("ignore")
    token = jwt.encode({"iss": token_issuer}, KEY, algorithm="HS256")
    try:
        jwt.decode(token, KEY, algorithms=["HS256"], issuer=expected)
    except jwt.InvalidTokenError:
        return False
    return True
