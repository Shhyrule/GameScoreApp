def main():
    from core.services.library_service import LibraryService
    from core.models.game_info import GameInfo
    from core.models.game_genre import GameGenre
    from core.bootstrap import build_library_service

    service = build_library_service()

    def print_games():
        for game in service._library._games:
            service.update_game(game)
            print(game, game.score)
        print('-')

    print_games()

    game = GameInfo()
    game.id = "埃尔登法环"
    game.genre = "ARPG"
    game.tags = ["game"]
    service.add_game(game)
    print_games()

    game.selected_dimensions = ["敌人设计", "探索反馈", "美术", "世界观", "优化与漏洞修复"]
    #game.genre = "AAVG"
    service.update_game(game)
    service = build_library_service()
    print_games()

    comments = [
        ["RPG系统深度", 0, 0],
        ["战斗系统深度", 1, 0],
        ["战斗手感", 1, 0],
        ["敌人设计", 0, 0],
        ["探索反馈", 0, 0],
        ["美术", 0, 0],
        ["音乐", 2, 0],
        ["世界观", 0, 0],
        ["优化与漏洞修复", 1, 0],
        ["难度曲线", 0, 0]
    ]
    for comment in comments:
        service.insert_game_comment(comment[0], game.id, comment[1], comment[2], "")
    service.update_game(game)
    print_games()

    game1 = GameInfo()
    game1.id = "影之刃零"
    game1.genre = "ARPG"
    game1.selected_dimensions = ["敌人设计", "美术", "音乐", "世界观", "优化与漏洞修复", ]
    service.add_game(game1)
    comments = [
        ["RPG系统深度", 1, 0],
        ["战斗手感", 0, 0],
        ["敌人设计", 0, 0],
        ["美术", 0, 0],
        ["音乐", 0, 0],
        ["优化与漏洞修复", 2, 0],
        ["难度曲线", 2, 0]
    ]
    for comment in comments:
        service.insert_game_comment(comment[0], game1.id, comment[1], comment[2], "")
    service.insert_game_comment_with_shift("战斗系统深度", game1.id, 1, 0, "")
    service.push_back_game_comment("探索反馈", game1.id, 0, "")
    service.push_back_game_comment("世界观", game1.id, 0, "")
    print_games()

    service = build_library_service()
    print_games()

    service.remove_game("埃尔登法环")
    service.remove_game(game1.id)
    print_games()



if __name__ == "__main__":
    main()
