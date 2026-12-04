class AppError(Exception):
    """应用异常类"""
    pass

class RecoverableError(Exception):
    """可恢复异常"""
    pass

class FatalError(Exception):
    """致命错误"""
    pass