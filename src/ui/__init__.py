def cli_main():
    from .cli import main
    return main()

def tui_main():
    from .tui import main
    return main()

__all__ = ['cli_main', 'tui_main']