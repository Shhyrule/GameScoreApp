import copy

class GameGenre:
    """游戏类型，如arpg，aavg"""
    def __init__(self):
        self.name:str = ""
        self.description:str = ""
        self.main_dimensions:list[str] = [] #必选的主要评价维度
        self.sub_dimensions:list[str] = [] #可选的次要评价维度

    def __copy__(self):
        new_one = GameGenre()
        new_one.name = self.name
        new_one.description = self.description
        new_one.main_dimensions = self.main_dimensions.copy()
        new_one.sub_dimensions = self.sub_dimensions.copy()
        return new_one

    def copy(self):
        return copy.copy(self)

    def __str__(self):
        return f"{self.name}, main{self.main_dimensions}, sub{self.sub_dimensions}"

class GameTag:
    """游戏标签，如开放世界"""
    def __init__(self):
        self.name = ""
        self.description = ""
        self.dimensions:list[str] = [] #游戏标签的评价维度

    def __copy__(self):
        new_one = GameTag()
        new_one.name = self.name
        new_one.description = self.description
        new_one.dimensions = self.dimensions.copy()
        return new_one

    def copy(self):
        return copy.copy(self)

    def __str__(self):
        return f"{self.name}, d{self.dimensions}"

def merge_genre(main_genre: GameGenre, sub_genre: GameGenre) -> GameGenre:
    """合并两个游戏类型，返回新对象，不修改入参"""
    ans = main_genre.copy()
    ans.sub_dimensions += [
        dimension 
        for dimension in sub_genre.main_dimensions + sub_genre.sub_dimensions
        if not (dimension in ans.main_dimensions or dimension in ans.sub_dimensions)
    ]
    return ans

def merge_genre_with_tag(genre: GameGenre, tag: GameTag) -> GameGenre:
    """合并一个游戏类型和一个游戏标签，返回新对象，不修改入参"""
    ans = genre.copy()
    ans.sub_dimensions += [
        dimension
        for dimension in tag.dimensions
        if not (dimension in ans.main_dimensions or dimension in ans.sub_dimensions)
    ]
    return ans