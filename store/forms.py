"""
Формы приложения store.
"""

from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import Customer, Order, Product, ProductReview


class CustomerRegistrationForm(UserCreationForm):
    """Форма регистрации покупателя."""
    email = forms.EmailField(required=True, label='Email')
    first_name = forms.CharField(max_length=100, required=True, label='Имя')
    last_name = forms.CharField(max_length=100, required=True, label='Фамилия')
    phone = forms.CharField(max_length=20, required=False, label='Телефон')
    address = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 2}),
        required=False,
        label='Адрес'
    )

    class Meta:
        model = Customer
        fields = ('username', 'email', 'first_name', 'last_name', 'phone', 'address', 'password1', 'password2')


class CheckoutForm(forms.ModelForm):
    """Форма оформления заказа."""
    first_name = forms.CharField(
        max_length=100,
        label='Имя',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Иван'})
    )
    last_name = forms.CharField(
        max_length=100,
        label='Фамилия',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Иванов'})
    )
    email = forms.EmailField(
        label='Email',
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'email@example.com'})
    )
    phone = forms.CharField(
        max_length=20,
        label='Телефон',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+7 (999) 123-45-67'})
    )
    address = forms.CharField(
        label='Адрес доставки',
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Город, улица, дом, квартира'})
    )
    payment_method = forms.ChoiceField(
        choices=Order.PAYMENT_CHOICES,
        label='Способ оплаты',
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'})
    )
    comment = forms.CharField(
        required=False,
        label='Комментарий к заказу',
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2})
    )
    promo_code = forms.CharField(
        required=False,
        label='Промокод',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Введите промокод'})
    )

    class Meta:
        model = Order
        fields = ['first_name', 'last_name', 'email', 'phone', 'address', 'payment_method', 'comment']


class AddToCartForm(forms.Form):
    """Форма добавления товара в корзину."""
    quantity = forms.DecimalField(
        min_value=0.01,
        max_digits=10,
        decimal_places=2,
        initial=1,
        label='Количество'
    )
    product_id = forms.IntegerField(widget=forms.HiddenInput())


class ProfileEditForm(forms.ModelForm):
    """Форма редактирования профиля."""
    class Meta:
        model = Customer
        fields = ['first_name', 'last_name', 'email', 'phone', 'address']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }


class ProductReviewForm(forms.ModelForm):
    """Форма отзыва о товаре."""
    class Meta:
        model = ProductReview
        fields = ['author_name', 'rating', 'text']
        widgets = {
            'author_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ваше имя'}),
            'rating': forms.Select(attrs={'class': 'form-select'}, choices=[(i, f'{i} ★') for i in range(1, 6)]),
            'text': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Ваш отзыв'}),
        }
