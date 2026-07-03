from .base import make_adapter_class

MetricaSampleAdapter = make_adapter_class("metrica_sample_tracking_data", ["tracking", "positional_freeze_frame"], "Sample tracking data only; not broad coverage.")

