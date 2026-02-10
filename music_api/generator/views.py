import random
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.contrib.auth import authenticate
from rest_framework.authtoken.models import Token
from django.shortcuts import render
from .models import MusicTrack
from .serializers import MusicTrackSerializer, RegisterSerializer, LoginSerializer
from .utils import process_music_request


def home(request):
    return render(request, 'home.html')

def app(request):
    return render(request, 'index.html')


# ======================================================
# ViewSets
# ======================================================

class UserViewSet(viewsets.ViewSet):
    permission_classes = [permissions.AllowAny]

    @action(detail=False, methods=['post'])
    def register(self, request):
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            token, _ = Token.objects.get_or_create(user=user)
            return Response({
                "message": "User registered successfully.",
                "token": token.key,
                "user_id": user.id
            })
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'])
    def login(self, request):
        serializer = LoginSerializer(data=request.data)
        if serializer.is_valid():
            user = authenticate(
                username=serializer.validated_data['username'],
                password=serializer.validated_data['password']
            )
            if user:
                token, _ = Token.objects.get_or_create(user=user)
                return Response({"token": token.key, "user_id": user.id})
            return Response({"error": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class GenerateMusicViewSet(viewsets.ModelViewSet):
    queryset = MusicTrack.objects.all()
    serializer_class = MusicTrackSerializer
    permission_classes = [permissions.IsAuthenticated]

    @action(detail=False, methods=['post'], url_path='generate')
    def generate_music_api(self, request):
        prompt = request.data.get("prompt")
        duration = int(request.data.get("duration", 30))

        if not prompt:
            return Response({"error": "Prompt is required"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            # Use the utils function to handle everything
            file_name = f"track_{random.randint(1000, 9999)}"
            result = process_music_request(prompt, duration=duration, filename=file_name)

            # Create database record
            music_track = MusicTrack.objects.create(
                user=request.user,
                title=f"{result['predicted_mood'].title()} Track",
                prompt=prompt,
                mood=result['predicted_mood'],
                sentiment=result['sentiment'],
                generated_music=f"music/{file_name}.wav"
            )

            serializer = MusicTrackSerializer(music_track)
            return Response({
                "message": "Music generated successfully!",
                "sentiment": result['sentiment'],
                "sentiment_score": result['score'],
                "mood": result['predicted_mood'],
                "duration": result['length_seconds'],
                "data": serializer.data
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            return Response({
                "error": "Music generation failed",
                "details": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['get'], url_path='history')
    def history(self, request):
        user_id = request.query_params.get("user_id")
        if user_id:
            queryset = MusicTrack.objects.filter(
                user_id=user_id).order_by("-created_at")
        else:
            queryset = MusicTrack.objects.filter(
                user=request.user).order_by("-created_at")
        serializer = MusicTrackSerializer(queryset, many=True)
        return Response(serializer.data)
