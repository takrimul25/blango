from blango_auth.models import User
from blog.api.serializers import PostSerializer, UserSerializer

class UserDetail(generics.RetrieveAPIView):
    lookup_field = "email"
    queryset = User.objects.all()
    serializer_class = UserSerializer
