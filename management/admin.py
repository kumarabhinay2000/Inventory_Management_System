# management/admin.py
from django.contrib import admin
from .models import Product

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'quantity', 'price', 'is_low_stock', 'added_on']
    list_filter = ['category', 'added_on']
    search_fields = ['name', 'sku', 'description']
    list_editable = ['quantity', 'price']
    
admin.site.site_header = "Inventory Management System"