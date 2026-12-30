"""Stockout Django management commands."""
import os
import sys

def main(args=None):
    os.environ['DJANGO_SETTINGS_MODULE'] = 'marketplace.settings'
    args = list(sys.argv[1:] if args is None else args)
    try:
        from django.core.management import execute_from_command_line
        execute(args, execute_from_command_line)
    except ModuleNotFoundError as error:
        from pathlib import Path
        manifest = Path(__file__).resolve().with_name("requirements.txt")
        raise SystemExit(
            f"Missing Python module {error.name!r} in {sys.executable}.\n"
            f'Install project dependencies with this interpreter:\n'
            f'"{sys.executable}" -m pip install -r "{manifest}"'
        ) from error


def execute(args, execute_from_command_line):
    if args[:1] == ['runserver']:
        if '--noreload' not in args:
            args.append('--noreload')
        if os.name == 'nt':
            import socket
            from django.core.management.commands.runserver import Command
            class ExclusiveServer(Command.server_cls):
                def server_bind(self):
                    self.allow_reuse_address = False
                    self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
                    super().server_bind()
            Command.server_cls = ExclusiveServer
    execute_from_command_line([__file__, *args])

if __name__ == '__main__':
    main()
