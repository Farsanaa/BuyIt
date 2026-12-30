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
        # Limit plain HTTP to Django's loopback development server. Keep
        # debug error pages off when the developer has DEBUG disabled.
        from django.contrib.staticfiles.management.commands.runserver import Command
        parser = Command().create_parser('manage.py', 'runserver')
        options = parser.parse_args(args[1:])
        address = options.addrport
        if not address:
            # Bind port zero directly. The OS reserves an available port in
            # the same operation, and Django prints the actual URL on bind.
            address = '[::1]:0' if options.use_ipv6 else '127.0.0.1:0'
            args.append(address)
        if address.isdecimal() or address.rpartition(':')[0] in (
            '127.0.0.1', '[::1]', 'localhost'
        ):
            from django.conf import settings
            settings.SECURE_SSL_REDIRECT = False
            settings.SESSION_COOKIE_SECURE = False
            settings.CSRF_COOKIE_SECURE = False
            settings.SECURE_HSTS_SECONDS = 0
            settings.ALLOWED_HOSTS = ['localhost', '127.0.0.1', '[::1]']
            if not settings.DEBUG and '--nostatic' not in args:
                args.append('--insecure')  # Django static files only
        if os.name == 'nt':
            import socket
            class ExclusiveServer(Command.server_cls):
                def server_bind(self):
                    self.allow_reuse_address = False
                    self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
                    super().server_bind()
            Command.server_cls = ExclusiveServer
    execute_from_command_line([__file__, *args])

if __name__ == '__main__':
    main()
