from werkzeug.http import parse_cookie


def cookies(header):
    return dict(parse_cookie(header))
