from django.urls import path
from . import views

urlpatterns = [
    path("meta/", views.meta),
    path("portfolio/", views.portfolio_snapshot),
    path("portfolio/bond/<str:bond_id>/", views.bond_detail),
    path("portfolio/bond/<str:bond_id>/pnl/", views.bond_pnl),
    path("portfolio/pnl/", views.portfolio_pnl),
    path("events/", views.events_list),
    path("bonds/", views.bonds_list),
]
