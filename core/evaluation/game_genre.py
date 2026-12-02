import copy

#游戏类型类
class GameGenre:
    def __init__(self):
        self.name = "" #游戏类型的名称
        self.main_dimensions = [] #评价的主要维度
        self.sub_dimensions = [] #评价的次要维度

    def __copy__(self):
        new_one = GameGenre()
        new_one.name = self.name
        new_one.main_dimensions = self.main_dimensions.copy()
        new_one.sub_dimensions = self.sub_dimensions.copy()
        return new_one

    def copy(self):
        return copy.copy(self)

class GameTag:
    def __init__(self):
        self.name = "" #游戏标签的名称
        self.dimensions = [] #游戏标签的评价维度

    def __copy__(self):
        new_one = GameTag()
        new_one.name = self.name
        new_one.dimensions = self.dimensions.copy()
        return new_one

    def copy(self):
        return copy.copy(self)

#将两个游戏类型合并，会将副类型的不重复评价维度附加到主类型的可选维度，返回一个新的对象
def merge_genre(main_genre: GameGenre, sub_genre: GameGenre) -> GameGenre:
    ans = main_genre.copy()
    ans.sub_dimensions += [
        dimension 
        for dimension in sub_genre.main_dimensions + sub_genre.sub_dimensions
        if not (dimension in ans.main_dimensions or dimension in ans.sub_dimensions)
    ]
    return ans

#将一个游戏类型和一个游戏标签合并，会将标签的所有不重复评价维度附加到游戏类型的可选维度，返回一个新的对象
def merge_genre_with_tag(genre: GameGenre, tag: GameTag) -> GameGenre:
    ans = genre.copy()
    ans.sub_dimensions += [
        dimension
        for dimension in tag.dimensions
        if not (dimension in ans.main_dimensions or dimension in ans.sub_dimensions)
    ]
    return ans