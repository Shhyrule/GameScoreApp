def main():
    import sys
    from PyQt6.QtWidgets import QApplication

    from app.widget.component.game_info_label import GameInfoLabel

    app = QApplication(sys.argv)
    label = GameInfoLabel()
    label.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
