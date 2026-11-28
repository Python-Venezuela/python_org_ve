"""Template tags that expose the public navigation."""

from django import template
from django.template import Context

from pyve_web.pyve_site.navigation import NavigationLink, SiteNavigation

register = template.Library()


class NavigationTags:
    """Reads hub links and the blog URL for the request that is rendering a page."""

    @staticmethod
    def navigation_hub(context: Context) -> list[NavigationLink]:
        """Returns the hub slots for the header and the footer."""
        return SiteNavigation.hub_links(request=context.get('request'))

    @staticmethod
    def blog_href(context: Context) -> str:
        """Returns the blog URL in the active language."""
        return SiteNavigation.blog_url(request=context.get('request'))


register.simple_tag(takes_context=True, name='navigation_hub')(NavigationTags.navigation_hub)
register.simple_tag(takes_context=True, name='blog_href')(NavigationTags.blog_href)
