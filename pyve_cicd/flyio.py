"""The two Fly apps and the command GitHub Actions uses to deploy them.

Development follows the dev branch. Production is a manual run from master.
`uv run run_fly_deploy` is that command. It does not live in the image
that serves the site.
"""

import logging
import os
import secrets
import subprocess
from typing import NoReturn

logger = logging.getLogger(__name__)

DEVELOPMENT = 'development'
PRODUCTION = 'production'
ORGANIZATION = 'python-venezuela'
# One org token deploys both apps. flyctl receives it as --access-token.
TOKEN_ENV = 'CICD_FLY_API_TOKEN'

# Same name on both apps. A setting for one environment uses DEV_ or PROD_.
SHARED_SECRETS = (
    'CICD_PYVE_FROM_EMAIL',
    'CICD_EMAIL_HOST',
    'CICD_EMAIL_PORT',
    'CICD_EMAIL_HOST_USER',
    'CICD_EMAIL_HOST_PASSWORD',
    'CICD_DJANGO_ADMIN_URL_PATH',
    'CICD_WAGTAIL_ADMIN_URL_PATH',
)

SHARED_ENVIRONMENT = {
    'CICD_PORT': '8000',
    'CICD_WEB_WORKERS': '1',
    'CICD_WEB_THREADS': '2',
}


class FlyIOApp:
    """One Fly app: where it deploys from, and what it needs to boot."""

    def __init__(
        self,
        name: str,
        config_file: str,
        git_ref: str,
        settings_module: str,
        environment: dict[str, str],
        secrets: tuple[str, ...],
    ) -> None:
        """Store the facts for this app. Nothing here talks to Fly yet."""
        self.name = name
        self.config_file = config_file
        self.git_ref = git_ref
        self.settings_module = settings_module
        self.environment = environment
        self.secrets = secrets


class FlyIODeployments:
    """Development and production on Fly, and the flyctl calls that ship them."""

    def __init__(self) -> None:
        """Build the two apps. Both live in the python-venezuela Fly org."""
        self.organization = ORGANIZATION
        self.development = FlyIOApp(
            name='python-org-ve-dev',
            config_file='fly.dev.toml',
            git_ref='refs/heads/dev',
            settings_module='pyve_web.settings.dev',
            environment={
                **SHARED_ENVIRONMENT,
                'DJANGO_SETTINGS_MODULE': 'pyve_web.settings.dev',
                'DJANGO_DEBUG': 'false',
                'ALLOWED_HOSTS': 'dev.python.org.ve',
                'CSRF_TRUSTED_ORIGINS': 'https://dev.python.org.ve',
                'WAGTAILADMIN_BASE_URL': 'https://dev.python.org.ve',
            },
            secrets=SHARED_SECRETS
            + (
                'DEV_SECRET_KEY',
                'DEV_DATABASE_URL',
                'DEV_AWS_BUCKET',
                'DEV_AWS_ACCESS_KEY_ID',
                'DEV_AWS_SECRET_ACCESS_KEY',
                'DEV_AWS_ENDPOINT_URL',
                'DEV_BASIC_AUTH_USER',
                'DEV_BASIC_AUTH_PASSWORD',
            ),
        )
        self.production = FlyIOApp(
            name='python-org-ve-prod',
            config_file='fly.prod.toml',
            git_ref='refs/heads/master',
            settings_module='pyve_web.settings.prod',
            environment={
                **SHARED_ENVIRONMENT,
                'DJANGO_SETTINGS_MODULE': 'pyve_web.settings.prod',
                'ALLOWED_HOSTS': 'www.python.org.ve',
                'CSRF_TRUSTED_ORIGINS': 'https://www.python.org.ve',
                'WAGTAILADMIN_BASE_URL': 'https://www.python.org.ve',
            },
            secrets=SHARED_SECRETS
            + (
                'PROD_SECRET_KEY',
                'PROD_DATABASE_URL',
                'PROD_AWS_BUCKET',
                'PROD_AWS_ACCESS_KEY_ID',
                'PROD_AWS_SECRET_ACCESS_KEY',
                'PROD_AWS_ENDPOINT_URL',
            ),
        )

    def app_for(self, target: str) -> FlyIOApp:
        """Return the development or production app."""
        if target == DEVELOPMENT:
            return self.development
        if target == PRODUCTION:
            return self.production
        self.abort(f'Unknown Fly target: {target}')

    def target_from_github(self) -> str:
        """A push is always development. A manual run uses FLY_DEPLOY_TARGET."""
        event_name = os.environ.get('GITHUB_EVENT_NAME', '').strip()
        if event_name == 'push':
            return DEVELOPMENT
        chosen = os.environ.get('FLY_DEPLOY_TARGET', '').strip()
        return chosen or DEVELOPMENT

    def app_for_github(self) -> FlyIOApp:
        """Pick the app for this GitHub event, or stop if the branch is wrong."""
        event_name = os.environ.get('GITHUB_EVENT_NAME', '').strip()
        git_ref = os.environ.get('GITHUB_REF', '').strip()
        target = self.target_from_github()
        app = self.app_for(target=target)
        if target == PRODUCTION and event_name != 'workflow_dispatch':
            self.abort('Production does not deploy on push.')
        if git_ref != app.git_ref:
            self.abort(f'{app.name} only deploys from {app.git_ref}. This ref is {git_ref}.')
        return app

    def abort(self, message: str) -> NoReturn:
        """Log why this deploy stops, then leave with a failing status."""
        logger.error(message)
        raise SystemExit(1)

    def github_token(self) -> str:
        """The one deploy token GitHub injected, or an empty string."""
        return os.environ.get(TOKEN_ENV, '').strip()

    def flyctl(self, app: FlyIOApp, arguments: list[str]) -> None:
        """Run flyctl for one app.

        GitHub stores CICD_FLY_API_TOKEN. This passes it as --access-token.
        The log names that flag and leaves the value out. A token already
        sitting in the environment is removed so it cannot win over the flag.
        """
        token = self.github_token()
        if not token:
            self.abort(f'Missing {TOKEN_ENV}.')
        environment = os.environ.copy()
        environment.pop('FLY_API_TOKEN', None)
        environment.pop('FLY_ACCESS_TOKEN', None)
        command = ['flyctl', '--access-token', token, *arguments]
        logger.info('Running flyctl --access-token <set> %s', ' '.join(arguments))
        try:
            subprocess.run(command, check=True, env=environment)
        except FileNotFoundError:
            self.abort('flyctl is not installed.')
        except subprocess.CalledProcessError as error:
            self.abort(f'flyctl exited {error.returncode}.')

    def deploy(self) -> None:
        """Ship the app GitHub asked for. Fly reads the toml, not this class, for the machine config."""
        app = self.app_for_github()
        logger.info('Deploying %s with %s.', app.name, app.config_file)
        self.flyctl(
            app=app,
            arguments=[
                'deploy',
                '--config',
                app.config_file,
                '--org',
                self.organization,
                '--remote-only',
                '--ha=false',
            ],
        )

    def create_app(self, app: FlyIOApp) -> None:
        """Create the empty app in the python-venezuela org. Deploy comes after."""
        self.flyctl(
            app=app,
            arguments=['apps', 'create', app.name, '--org', self.organization],
        )

    def publish_token(self) -> None:
        """Hand CICD_FLY_API_TOKEN to the deploy job.

        GitHub gives a job one environment. cicd_env holds this token.
        The deploy job opens development or production, so it cannot
        read cicd_env. The value is masked and written for that job.
        """
        token = self.github_token()
        if not token:
            self.abort(f'Missing {TOKEN_ENV}.')
        output_path = os.environ.get('GITHUB_OUTPUT', '').strip()
        if not output_path:
            self.abort('Missing GITHUB_OUTPUT.')
        print(f'::add-mask::{token}', flush=True)
        delimiter = f'CICD_{secrets.token_hex(16)}'
        with open(output_path, 'a', encoding='utf-8') as output:
            output.write(f'{TOKEN_ENV}<<{delimiter}\n')
            output.write(f'{token}\n')
            output.write(f'{delimiter}\n')


def cli_run_fly_deploy() -> None:
    """Entry point for `uv run run_fly_deploy`."""
    logging.basicConfig(level=logging.INFO)
    FlyIODeployments().deploy()


def cli_publish_cicd_token() -> None:
    """Entry point for `uv run run_fly_publish_token`."""
    logging.basicConfig(level=logging.INFO)
    FlyIODeployments().publish_token()
