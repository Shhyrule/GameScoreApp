class AppError(Exception):
    """应用异常类"""
    pass

class RecoverableError(Exception):
    """可恢复异常"""
    def __init__(self, message: str):
        self.message = message

class FatalError(Exception):
    """致命错误"""
    pass