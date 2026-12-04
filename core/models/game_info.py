import copy

class GameInfo:
    def __init__(self):
        self.name:str = ""
        self.genre:str = ""
        self.tags:list[str] = []
        self.selected_dimensions: list[str] = []
        self.grade: int = -1#游戏的总评价，-1表示未完成评价

    def __copy__(self):
        new_one:GameInfo = GameInfo()
        new_one.name = self.name
        new_one.genre = self.genre
        new_one.tags = self.tags.copy()
        new_one.selected_dimensions = self.selected_dimensions.copy()
        new_one.grade = self.grade
        return new_one

    def copy(self):
        return copy.copy(self)

    def __str__(self):
        return f"{self.name} genre:{self.genre} tags:{self.tags}"