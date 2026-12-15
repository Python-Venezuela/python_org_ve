"""Las dos apps de Fly y el comando con el que GitHub Actions las despliega.

La rama elige el entorno. main publica producción y dev publica desarrollo.
Cualquier otra rama no despliega. Da lo mismo si el evento es un push o una
corrida a mano: manda la rama desde la que corre el workflow.
`uv run run_fly_deploy` hace el deploy. No vive en la imagen que sirve el sitio.
`uv run run_fly_plan` le dice al workflow cuál entorno abrir.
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
    'CICD_TURNSTILE_SITE_KEY',
    'CICD_TURNSTILE_SECRET_KEY',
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
    """Desarrollo y producción en Fly, y las llamadas a flyctl que las publican.

    BRANCH_ENVIRONMENTS es el único mapa de rama a entorno. main publica
    producción y dev publica desarrollo. El workflow pregunta aquí antes de
    abrir el entorno y antes de correr el job Deploy.
    """

    # Una sola tabla. El workflow y el deploy leen esta misma tabla.
    BRANCH_ENVIRONMENTS: dict[str, str] = {
        'refs/heads/main': PRODUCTION,
        'refs/heads/dev': DEVELOPMENT,
    }

    @classmethod
    def git_ref_for(cls, *, target: str) -> str:
        """Devuelve la rama que publica este entorno, según BRANCH_ENVIRONMENTS."""
        for git_ref, name in cls.BRANCH_ENVIRONMENTS.items():
            if name == target:
                return git_ref
        raise ValueError(f'Ninguna rama de BRANCH_ENVIRONMENTS apunta a {target}.')

    def __init__(self) -> None:
        """Arma las dos apps. Las dos viven en la organización python-venezuela de Fly."""
        self.organization = ORGANIZATION
        self.development = FlyIOApp(
            name='python-org-ve-dev',
            config_file='fly.dev.toml',
            git_ref=self.git_ref_for(target=DEVELOPMENT),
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
            git_ref=self.git_ref_for(target=PRODUCTION),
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

    def plan_for_ref(self, *, git_ref: str) -> dict[str, str] | None:
        """El entorno, el módulo de settings y la URL pública de esta rama.

        Devuelve None cuando la rama no está en BRANCH_ENVIRONMENTS.
        En ese caso el workflow corre, pero el job Deploy se salta.
        """
        target = self.BRANCH_ENVIRONMENTS.get(git_ref, '')
        if not target:
            return None
        app = self.app_for(target=target)
        return {
            'target': target,
            'settings': app.settings_module,
            'url': app.environment['WAGTAILADMIN_BASE_URL'],
        }

    def target_from_github(self) -> str:
        """La rama del evento elige el entorno, en un push y en una corrida a mano."""
        git_ref = os.environ.get('GITHUB_REF', '').strip()
        plan = self.plan_for_ref(git_ref=git_ref)
        if plan is None:
            self.abort(f'Esta rama no despliega: {git_ref or "(vacía)"}.')
        return plan['target']

    def app_for_github(self) -> FlyIOApp:
        """Elige la app de esta rama. Si la rama no despliega, se detiene."""
        git_ref = os.environ.get('GITHUB_REF', '').strip()
        target = self.target_from_github()
        app = self.app_for(target=target)
        if git_ref != app.git_ref:
            self.abort(f'{app.name} solo se despliega desde {app.git_ref}. Esta referencia es {git_ref}.')
        return app

    def publish_github_plan(self) -> None:
        """Escribe en GITHUB_OUTPUT si esta corrida despliega y a qué entorno.

        El job Deploy lee deploy, target, settings y url. Si la rama no está
        en el mapa, deploy queda en false y ese job se salta sin abrir entorno.
        """
        output_path = os.environ.get('GITHUB_OUTPUT', '').strip()
        if not output_path:
            self.abort('Falta GITHUB_OUTPUT. Este comando corre dentro de GitHub Actions.')
        git_ref = os.environ.get('GITHUB_REF', '').strip()
        plan = self.plan_for_ref(git_ref=git_ref)
        if plan is None:
            lines = ['deploy=false', 'target=', 'settings=', 'url=']
            logger.info('La rama %s no despliega. El job Deploy se salta.', git_ref or '(vacía)')
        else:
            lines = [
                'deploy=true',
                f'target={plan["target"]}',
                f'settings={plan["settings"]}',
                f'url={plan["url"]}',
            ]
            logger.info('La rama %s despliega el entorno %s.', git_ref, plan['target'])
        with open(output_path, 'a', encoding='utf-8') as handle:
            handle.write('\n'.join(lines) + '\n')

    def abort(self, message: str) -> NoReturn:
        """Log why this deploy stops, then leave with a failing status."""
        logger.error(message)
        raise SystemExit(1)

    def github_token(self) -> str:
        """The one deploy token GitHub injected, or an empty string."""
        return os.environ.get(TOKEN_ENV, '').strip()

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
            value = os.environ.get(name, '')
            if value == '' or '\n' in value or '\r' in value:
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
    """Punto de entrada de `uv run run_fly_deploy`."""
    logging.basicConfig(level=logging.INFO)
    FlyIODeployments().deploy()


def cli_run_fly_plan() -> None:
    """Punto de entrada de `uv run run_fly_plan`.

    Le dice al workflow cuál entorno abrir. Si la rama no despliega,
    deja deploy=false y el job Deploy se salta.
    """
    logging.basicConfig(level=logging.INFO)
    FlyIODeployments().publish_github_plan()
