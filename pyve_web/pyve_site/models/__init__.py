"""Modelos de Wagtail del sitio público.

blog.py guarda la portada, el blog y la página de la lista: PyVEHomePageModel,
PyVEBlogPageModel, PyVEBlogPostPageModel y JoinListPageModel.

hub.py guarda las páginas de la comunidad, el índice y la ficha de cada
evento, las charlas, el directorio, el fragmento de organizadores y Legado.
También están ahí las bases abstractas CommunityBodyPageModel y
DraftNoticePageMixin, que esas páginas comparten.

Un modelo que no sea de Wagtail puede vivir después en su propio módulo,
al lado de estos, y reexportarse desde aquí. Los bloques de StreamField
no entran. El título del hub sigue en community.HubHeadingBlock: la
migración 0006 lo importa por esa ruta.
"""

from pyve_web.pyve_site.models.blog import (
    JoinListPageModel,
    PyVEBlogPageModel,
    PyVEBlogPostPageModel,
    PyVEHomePageModel,
)
from pyve_web.pyve_site.models.hub import (
    AboutPageModel,
    CodeOfConductPageModel,
    CommunityBodyPageModel,
    ContributePageModel,
    DraftNoticePageMixin,
    EventIndexPageModel,
    EventPageModel,
    EventTalkModel,
    GovernancePageModel,
    LegacyPageModel,
    OrganizerModel,
    OrganizersPageModel,
    ResourcesPageModel,
)

__all__ = [
    'AboutPageModel',
    'CodeOfConductPageModel',
    'CommunityBodyPageModel',
    'ContributePageModel',
    'DraftNoticePageMixin',
    'EventIndexPageModel',
    'EventPageModel',
    'EventTalkModel',
    'GovernancePageModel',
    'JoinListPageModel',
    'LegacyPageModel',
    'OrganizerModel',
    'OrganizersPageModel',
    'PyVEBlogPageModel',
    'PyVEBlogPostPageModel',
    'PyVEHomePageModel',
    'ResourcesPageModel',
]
