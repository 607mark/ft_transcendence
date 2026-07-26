"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.staticfiles.urls import staticfiles_urlpatterns
from django.urls import path, re_path
from django.views.static import serve

from apps.chat import views as chat_views
from apps.game import views as game_views
from apps.tournaments import views as tournament_views
from apps.users import views as user_views
from core.views import health

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/health', health),
    path('api/v1/auth/signup', user_views.SignupView.as_view()),
    path('api/v1/auth/login', user_views.LoginView.as_view()),
    path('api/v1/auth/logout', user_views.LogoutView.as_view()),
    path('api/v1/presence/ping', user_views.PresencePingView.as_view()),
    path('api/v1/profile/me', user_views.ProfileView.as_view()),
    path('api/v1/users/search', user_views.UserSearchView.as_view()),
    path('api/v1/users/<int:user_id>', user_views.UserPublicProfileView.as_view()),
    path('api/v1/friends', user_views.FriendsView.as_view()),
    path('api/v1/messages', chat_views.MessagesView.as_view()),
    path('api/v1/tournaments', tournament_views.TournamentListCreateView.as_view()),
    path('api/v1/tournaments/<int:tournament_id>', tournament_views.TournamentDetailView.as_view()),
    path('api/v1/tournaments/<int:tournament_id>/register', tournament_views.TournamentRegistrationView.as_view()),
    path('api/v1/tournaments/<int:tournament_id>/start', tournament_views.TournamentStartView.as_view()),
    path('api/v1/tournaments/matches/<int:match_id>/room', tournament_views.TournamentMatchRoomView.as_view()),
    path('api/v1/stats/leaderboard', game_views.LeaderboardView.as_view()),
    path('api/v1/stats/history', game_views.MatchHistoryView.as_view()),
    path('api/v1/stats/summary', game_views.StatsSummaryView.as_view()),
    # Explicit room creation for online Pong. WebSocket joins must target
    # an existing code from this endpoint; raw socket connects no longer
    # create rooms implicitly.
    path('api/v1/game/settings', game_views.GameSettingsView.as_view()),
    path('api/v1/game/rooms', game_views.CreateRoomView.as_view()),
]

if settings.DEBUG:
    urlpatterns += staticfiles_urlpatterns()

# django.conf.urls.static.static() returns [] when DEBUG is False, so it only
# ever worked locally. Under docker-compose nginx aliased /media/ and covered
# for that; on a PaaS there is no nginx, so Django has to serve uploads itself.
if settings.SERVE_MEDIA_FILES:
    urlpatterns += [
        re_path(
            r'^media/(?P<path>.*)$',
            serve,
            {'document_root': settings.MEDIA_ROOT},
        ),
    ]
elif settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
