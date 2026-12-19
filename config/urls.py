from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path

from solar import views

urlpatterns = [
    path("", views.home, name="home"),
    path("result/", views.result, name="result"),
    path("dataset/", views.intake, name="intake"),
    path("history/", views.history, name="history"),
    path("records/", views.records, name="records"),
    path("change/", views.change, name="change"),
    path("login/", LoginView.as_view(template_name="login.html"), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
]
