from django.core.management.base import BaseCommand
from django.db.models import Min
from auctions.models import Category


class Command(BaseCommand):
    help = 'Update categories'

    def handle(self, *args, **options):

        def createCategories():
            CATEGORIES = [
                [0, 'Books'],
                [1, 'Clothing'],
                [2, 'Electronics'],
                [3, 'Furniture'],
                [4, 'Games'],
                [5, 'Movies'],
                [6, 'Music'],
                [7, 'Sports'],
                [8, 'Tickets'],
                [9, 'Toys'],
                [10, 'Vehicles'],
                [11, 'Others']
            ]

            for category in CATEGORIES:
                Category.objects.get_or_create(
                    id=category[0], name=category[1])

            print("\n\nDone!\n\n")

        def deleteDuplicates():
            categories = Category.objects.values('slug').annotate(id=Min('id'))
            for category in categories:
                duplicates = Category.objects.filter(
                    slug=category['slug']).exclude(id=category['id'])
                duplicates.delete()

            print("\n\nDone!\n\n")

        def elections():
            print("\n\nChoose what do you want to do: \n\n")
            election = int(input("1: Add Categories; 2: Delete Duplicates: "))
            if election == 1:
                createCategories()

            elif election == 2:
                deleteDuplicates()

            else:
                print("Invalid option")
                elections()

        elections()
