"""The two Fly apps and the command GitHub Actions uses to deploy them.

Development follows the dev branch. Production is a manual run from master.
`uv run run_fly_deploy` is that command. It does not live in the image
that serves the site.
"""

import logging
import os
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

    def read_setting(self, value: str) -> tuple[str, bool]:
        """Return the text and whether a value was stored.

        gh secret set and the GitHub UI often store a final newline.
        That is still one value. A line break in the middle is stored
        but unusable, so the text comes back empty and present stays true.
        """
        if value.strip('\r\n') == '':
            return '', False
        trimmed = value.strip('\r\n')
        if '\n' in trimmed or '\r' in trimmed:
            return '', True
        return trimmed, True

    def configured_secret(self, name: str) -> str:
        """The GitHub secret for this name, or the variable when the secret is empty.

        The workflow passes the secret as NAME and the variable as
        NAME__FROM_VAR. They are not combined in a GitHub expression,
        because `secrets.NAME || vars.NAME` can arrive empty.
        """
        for key in (name, f'{name}__FROM_VAR'):
            text, present = self.read_setting(value=os.environ.get(key, ''))
            if present:
                return text
        return ''

    def github_token(self) -> str:
        """The one deploy token GitHub injected, or an empty string."""
        return self.configured_secret(name=TOKEN_ENV)

    def run_flyctl(
        self,
        arguments: list[str],
        check: bool,
        capture: bool,
        stdin: str | None = None,
    ) -> subprocess.CompletedProcess[str]:
        """Run flyctl. The token is an argument, and it is not logged.

        GitHub stores CICD_FLY_API_TOKEN. A leftover FLY_API_TOKEN in the
        environment is removed so it cannot override --access-token.
        stdin is for secret values. It is not written to the log.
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
            return subprocess.run(
                command,
                check=check,
                env=environment,
                capture_output=capture,
                text=True,
                input=stdin,
            )
        except FileNotFoundError:
            self.abort('flyctl is not installed.')
        except subprocess.CalledProcessError as error:
            self.abort(f'flyctl exited {error.returncode}.')

    def flyctl(self, app: FlyIOApp, arguments: list[str]) -> None:
        """Run flyctl for one app and stop if it fails."""
        self.run_flyctl(arguments=arguments, check=True, capture=False)

    def org_app_names(self) -> set[str]:
        """App names currently in the python-venezuela org."""
        listed = self.run_flyctl(
            arguments=['apps', 'list', '--org', self.organization, '--quiet'],
            check=False,
            capture=True,
        )
        if listed.returncode != 0:
            detail = (listed.stderr or listed.stdout or '').strip()
            self.abort(detail or f'flyctl exited {listed.returncode}.')
        return {line.strip() for line in listed.stdout.splitlines() if line.strip()}

    def ensure_app(self, app: FlyIOApp) -> None:
        """Create the app when python-venezuela does not have it yet.

        deploy fails with "app not found" until this exists. A name taken
        by another organization still fails at create time.
        """
        if app.name in self.org_app_names():
            logger.info('Fly app %s is already in %s.', app.name, self.organization)
            return
        logger.info('Creating Fly app %s in %s.', app.name, self.organization)
        self.create_app(app=app)

    def deploy(self) -> None:
        """Ship the app GitHub asked for.

        fly deploy has no --org flag. The app line in the toml is the app
        this creates in python-venezuela when it is missing.
        """
        app = self.app_for_github()
        logger.info('Deploying %s with %s.', app.name, app.config_file)
        self.ensure_app(app=app)
        self.stage_app_secrets(app=app)
        self.flyctl(app=app, arguments=self.deploy_arguments(app=app))

    def deploy_arguments(self, app: FlyIOApp) -> list[str]:
        """fly deploy flags, including the non-secret machine environment.

        The toml has the same values. Passing them here is what the
        release actually sets on the machines.
        """
        arguments = [
            'deploy',
            '--config',
            app.config_file,
            '--remote-only',
            '--ha=false',
        ]
        for name, value in app.environment.items():
            arguments.extend(['--env', f'{name}={value}'])
        return arguments

    def stage_app_secrets(self, app: FlyIOApp) -> None:
        """Stage every secret this app needs. The deploy that follows applies them.

        Values come from the GitHub environment for this deploy. Basic
        auth, the Django secret, the database, and Spaces all go through
        this one import. The values ride on stdin, so the log lists names
        only. A missing name stops the deploy.
        """
        missing = []
        lines = []
        for name in app.secrets:
            value = self.configured_secret(name=name)
            if value == '':
                missing.append(name)
                continue
            lines.append(f'{name}={value}')
        if missing:
            self.abort('Missing secrets: ' + ', '.join(missing))
        logger.info('Staging secrets on %s: %s.', app.name, ', '.join(app.secrets))
        self.run_flyctl(
            arguments=['secrets', 'import', '--stage', '--app', app.name],
            check=True,
            capture=False,
            stdin='\n'.join(lines) + '\n',
        )

    def create_app(self, app: FlyIOApp) -> None:
        """Create the empty app in the python-venezuela org. Deploy comes after."""
        self.flyctl(
            app=app,
            arguments=['apps', 'create', app.name, '--org', self.organization],
        )


def cli_run_fly_deploy() -> None:
    """Entry point for `uv run run_fly_deploy`."""
    logging.basicConfig(level=logging.INFO)
    FlyIODeployments().deploy()
