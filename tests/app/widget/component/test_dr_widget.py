def main():
    import sys
    from PyQt6.QtWidgets import QApplication

    from app.widget.component.dimension_ranking_widget import DimensionRankingWidget
    from core.bootstrap import build_library_service

    app = QApplication(sys.argv)
    widget = DimensionRankingWidget()
    service = build_library_service()
    print(service.get_all_dimension_ids())
    widget.init_ranking(service.get_dimension("美术"), service.get_all_games())
    for game in service.get_all_games():
        widget.add_ready_game_id(game.id, game.name)
    widget.show()



    sys.exit(app.exec())


    print("ok?")


if __name__ == "__main__":
    main()
