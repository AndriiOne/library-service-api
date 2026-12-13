from django.contrib.auth import get_user_model


def sample_user(**params):
    defaults = {
        "email": "user@user.com",
        "password": "testpass",
        "first_name": "User",
        "last_name": "User",
    }
    defaults.update(params)

    return get_user_model().objects.create_user(**defaults)
