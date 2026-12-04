from core.services.library_service import LibraryService
from core.models.game_info import GameInfo
from core.bootstrap import build_library_service

service = build_library_service()

def print_games():
    for game in service._library._games:
        print(game)
    print('-')

print_games()

game = GameInfo()
game.name = "埃尔登法环"
game.genre = "ARPG"
game.tags = ["game"]
service.add_game(game)
print_games()

game.selected_dimensions = ["敌人设计", "探索反馈", "美术", "世界观", "优化与漏洞修复"]
game.genre = "AAVG"
service.update_game(game)
print(game)
#service = build_library_service()
print_games()

service.remove_game("埃尔登法环")
for game in service._library._games:
    print(game)
print_games()