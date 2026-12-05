import os

RESOURCE_DIR = os.path.dirname(os.path.abspath(__file__))

def get_res_path(*parts: str) -> str:
    return os.path.join(RESOURCE_DIR, *parts)