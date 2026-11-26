import sys


def main() -> None:
    from hidemyemail_generator.toolkit import configure_utf8_console, toolkit_main_menu

    configure_utf8_console()
    if len(sys.argv) > 1:
        from hidemyemail_generator.main import cli

        cli()
    else:
        toolkit_main_menu()


if __name__ == "__main__":
    main()
