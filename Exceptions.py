class ErrorEmptyFile(Exception):
    def __init__(self, **kwargs: object) -> None:
        super().__init__(kwargs.get('message',None))
        
class ErrorBulkStructure(Exception):
    def __init__(self, **kwargs: object) -> None:
        super().__init__(kwargs.get('message',None))
        
class ErrorDataFrameXpath(Exception):
    def __init__(self, **kwargs: object) -> None:
        super().__init__(kwargs.get('message',None))
        
class ErrorUnsupportOperation(Exception):
    def __init__(self, **kwargs: object) -> None:
        super().__init__(kwargs.get('message',None))