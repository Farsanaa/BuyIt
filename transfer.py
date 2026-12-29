"""Run python transfer.py for a rehearsal or add --copy for Supabase."""
import argparse
import os
import django

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--copy", action="store_true")
    args = parser.parse_args()
    os.environ["DJANGO_SETTINGS_MODULE"] = "marketplace.settings"
    django.setup()
    from marketplace.transfer import transfer
    transfer(rehearse=not args.copy)
