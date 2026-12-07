def main():
    import sys
    from PyQt6.QtWidgets import QApplication

    from app.widget.component.icon_selector import IconSelector

    app = QApplication(sys.argv)
    icon_selector = IconSelector()
    icon_selector.icon_name = "HHH"
    icon_selector.show()
    icon_selector.refresh_icon()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
