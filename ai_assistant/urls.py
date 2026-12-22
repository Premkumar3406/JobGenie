from django.urls import path

from . import views


urlpatterns = [
    path("message/", views.message, name="chatbot_message"),
    path("history/", views.history, name="chatbot_history"),
]
