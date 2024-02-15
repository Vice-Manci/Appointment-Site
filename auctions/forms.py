from django import forms
from django.utils import timezone

from .models import listings, comments, Bids

from decimal import Decimal


class create_auction(forms.ModelForm):
    end_time = forms.DateTimeField(
        input_formats=['%Y-%m-%d %H:%M'],
        widget=forms.DateTimeInput(attrs={
            'class': 'form-control datetimepicker-input',
            'data-target': '#datetimepicker'
        }),
        help_text="Enter the end date and time for the auction in the format 'YYYY-MM-DD HH:MM'"
    )

    class Meta:
        model = listings
        fields = ['title', 'description',
                  'category', 'price', 'image', 'end_time']
        widgets = {
            'image': forms.ClearableFileInput(attrs={'required': 'required'}),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user')
        super().__init__(*args, **kwargs)
        self.instance.user = user

    def clean_end_time(self):
        end_time = self.cleaned_data.get('end_time')
        if end_time and end_time < timezone.now():
            raise forms.ValidationError("End time must be in the future.")
        return end_time


class add_comment(forms.ModelForm):
    class Meta:
        model = comments
        fields = ["comment", ]

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user')
        super(add_comment, self).__init__(*args, **kwargs)
        user = forms.CharField()
        comment = forms.CharField(max_length=500)

        if user:
            self.fields['user'] = forms.CharField(
                initial=self.user, widget=forms.HiddenInput())


class add_bid(forms.ModelForm):
    class Meta:
        model = Bids
        fields = ["amount", ]

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user')
        self.listing = kwargs.pop('listing')
        super(add_bid, self).__init__(*args, **kwargs)
        user = forms.CharField()
        amount = forms.DecimalField(
            max_digits=10, decimal_places=2, initial=0.0)

        if user is not None:
            self.fields['user'] = forms.CharField(
                initial=self.user, widget=forms.HiddenInput())

    def clean_amount(self):
        max_bid = float(99999999.99)
        amount = self.cleaned_data['amount']
        min_bid = self.listing.price
        highest_bid = Bids.objects.filter(
            listing=self.listing).order_by('-amount').first()
        if highest_bid:
            min_bid = highest_bid.amount + Decimal('0.01')
        if amount < min_bid:
            raise forms.ValidationError(f"The minimum bid is {min_bid}")
        if amount > max_bid:
            raise forms.ValidationError(
                "The ceiling of the bid has reached, please wait for the end of it.")
        return amount


class end_auction_form(forms.Form):
    pass
