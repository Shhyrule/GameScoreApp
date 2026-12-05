import copy
from datetime import date

class GameInfo:
    def __init__(self):
        self.id:str = ""
        self.name:str = ""
        self.genre:str = ""
        self.tags:list[str] = []
        self.selected_dimensions: list[str] = []
        self.grade: int = -1#游戏的总评价，-1表示未完成评价
        self.score: float = 0
        self.comment: str = ""
        self.last_game_time: date | None = None
        self.game_time: float = 0

    def __copy__(self):
        new_one:GameInfo = GameInfo()
        new_one.id = self.id
        new_one.name = self.name
        new_one.genre = self.genre
        new_one.tags = self.tags.copy()
        new_one.selected_dimensions = self.selected_dimensions.copy()
        new_one.grade = self.grade
        new_one.score = self.score
        new_one.comment = self.comment
        new_one.last_game_time = self.last_game_time
        new_one.game_time = self.game_time
        return new_one

    def copy(self):
        return copy.copy(self)

    def __str__(self):
        return f"{self.name} genre:{self.genre} tags:{self.tags} grade:{self.grade}"