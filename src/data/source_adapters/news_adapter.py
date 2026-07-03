from .base import make_adapter_class

NewsAdapter = make_adapter_class("gdelt", ["news_context"], "News discovery is noisy; evidence checks required.")

