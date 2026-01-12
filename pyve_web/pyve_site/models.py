from wagtail.models import Page
from pyve_web.pyve_subscribers.forms import PyVESubscriberModelForm


class PyVEHomePageModel(Page):
    template = 'pyve_site/home_page.html'

    def get_context(self, request, *args, **kwargs):
        context = super().get_context(request, *args, **kwargs)
        context['subscriber_form'] = PyVESubscriberModelForm()
        return context

    class Meta:
        verbose_name = 'PyVE Home Page'
