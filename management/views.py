from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Sum, Count, Q, Avg, F
from django.core.paginator import Paginator
from django.http import HttpResponse, JsonResponse
from django.contrib import messages
import csv
from .models import Product
from .forms import ProductForm, ProductSearchForm

def product_list(request):
    form = ProductSearchForm(request.GET or None)
    products = Product.objects.all().order_by('-added_on')
    
    # Apply filters
    if form.is_valid():
        search_query = form.cleaned_data.get('search')
        category_filter = form.cleaned_data.get('category')
        low_stock_only = form.cleaned_data.get('low_stock')
        
        if search_query:
            products = products.filter(
                Q(name__icontains=search_query) | 
                Q(description__icontains=search_query) |
                Q(sku__icontains=search_query)
            )
        
        if category_filter:
            products = products.filter(category=category_filter)
        
        if low_stock_only:
            products = products.filter(quantity__lte=F('reorder_level'))
    
    # Pagination
    paginator = Paginator(products, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Low stock alerts
    low_stock_products = Product.objects.filter(quantity__lte=F('reorder_level'))
    out_of_stock_products = Product.objects.filter(quantity=0)
    
    context = {
        'page_obj': page_obj,
        'form': form,
        'low_stock_count': low_stock_products.count(),
        'out_of_stock_count': out_of_stock_products.count(),
        'total_products': products.count(),
    }
    return render(request, "product_list.html", context)

def product_create(request):
    if request.method == 'POST':
        form = ProductForm(request.POST)
        if form.is_valid():
            product = form.save()
            messages.success(request, f'Product "{product.name}" created successfully!')
            return redirect('product_list')
    else:
        form = ProductForm()
    
    return render(request, "product_form.html", {'form': form, 'title': 'Add Product'})

def product_update(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        form = ProductForm(request.POST, instance=product)
        if form.is_valid():
            product = form.save()
            messages.success(request, f'Product "{product.name}" updated successfully!')
            return redirect('product_list')
    else:
        form = ProductForm(instance=product)
    
    return render(request, "product_form.html", {'form': form, 'title': 'Update Product'})

def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        product_name = product.name
        product.delete()
        messages.success(request, f'Product "{product_name}" deleted successfully!')
        return redirect('product_list')
    return render(request, "product_delete_confirm.html", {'product': product})

def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    return render(request, "product_detail.html", {'product': product})

def dashboard(request):
    # Quick stats
    total_products = Product.objects.count()
    total_quantity = Product.objects.aggregate(total=Sum('quantity'))['total'] or 0
    total_value = Product.objects.aggregate(total_value=Sum('price'))['total_value'] or 0
    low_stock_count = Product.objects.filter(quantity__lte=F('reorder_level')).count()
    out_of_stock_count = Product.objects.filter(quantity=0).count()
    
    # Category distribution
    category_stats = Product.objects.values('category').annotate(
        count=Count('id'),
        total_quantity=Sum('quantity')
    ).order_by('-count')
    
    # Recent products
    recent_products = Product.objects.order_by('-added_on')[:5]
    
    # Low stock alerts
    low_stock_products = Product.objects.filter(quantity__lte=F('reorder_level')).order_by('quantity')[:5]
    
    context = {
        'total_products': total_products,
        'total_quantity': total_quantity,
        'total_value': total_value,
        'low_stock_count': low_stock_count,
        'out_of_stock_count': out_of_stock_count,
        'category_stats': category_stats,
        'recent_products': recent_products,
        'low_stock_products': low_stock_products,
    }
    return render(request, 'dashboard.html', context)

def report(request):
    total_products = Product.objects.count()
    total_quantity = Product.objects.aggregate(total_quantity=Sum('quantity'))['total_quantity'] or 0
    total_value = Product.objects.aggregate(total_value=Sum('price'))['total_value'] or 0
    total_cost_value = Product.objects.aggregate(total_cost=Sum('cost_price'))['total_cost'] or 0
    
    # Advanced metrics
    low_stock_count = Product.objects.filter(quantity__lte=F('reorder_level')).count()
    out_of_stock_count = Product.objects.filter(quantity=0).count()
    avg_price = Product.objects.aggregate(avg_price=Avg('price'))['avg_price'] or 0
    avg_quantity = Product.objects.aggregate(avg_quantity=Avg('quantity'))['avg_quantity'] or 0
    
    # Category-wise analysis
    category_stats = Product.objects.values('category').annotate(
        count=Count('id'),
        total_quantity=Sum('quantity'),
        avg_price=Avg('price'),
        total_value=Sum('price')
    ).order_by('-count')
    
    # Top products by value
    top_products = Product.objects.annotate(
        total_value=F('quantity') * F('price')
    ).order_by('-total_value')[:10]

    context = {
        'total_products': total_products,
        'total_quantity': total_quantity,
        'total_value': total_value,
        'total_cost_value': total_cost_value,
        'low_stock_count': low_stock_count,
        'out_of_stock_count': out_of_stock_count,
        'avg_price': avg_price,
        'avg_quantity': avg_quantity,
        'category_stats': category_stats,
        'top_products': top_products,
    }
    return render(request, 'report.html', context)

def export_products_csv(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="products_export.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['SKU', 'Name', 'Category', 'Description', 'Quantity', 'Price', 'Cost Price', 'Reorder Level', 'Added On'])
    
    products = Product.objects.all().values_list('sku', 'name', 'category', 'description', 'quantity', 'price', 'cost_price', 'reorder_level', 'added_on')
    for product in products:
        writer.writerow(product)
    
    return response

def bulk_delete(request):
    if request.method == 'POST':
        selected_products = request.POST.getlist('selected_products')
        if selected_products:
            deleted_count = Product.objects.filter(id__in=selected_products).count()
            Product.objects.filter(id__in=selected_products).delete()
            messages.success(request, f'{deleted_count} products deleted successfully!')
        else:
            messages.warning(request, 'No products selected for deletion.')
    
    return redirect('product_list')

def chart_data(request):
    # Data for charts
    category_data = Product.objects.values('category').annotate(
        count=Count('id'),
        total_quantity=Sum('quantity')
    )
    
    data = {
        'categories': [item['category'] for item in category_data],
        'counts': [item['count'] for item in category_data],
        'quantities': [item['total_quantity'] for item in category_data],
    }
    
    return JsonResponse(data)


'''from django.shortcuts import render,redirect,get_object_or_404
from .models import Product
from .forms import ProductForm
from django.db.models import Sum

def product_list(request):
    query=request.GET.get('search','')
    if query:
        products=Product.objects.filter(name__icontains=query)
    else:
        products=Product.objects.all()
    return render(request,"product_list.html",{'products':products})

from django.shortcuts import render, redirect
from .forms import ProductForm  # Make sure this is your actual form class

def product_create(request):
    if request.method == 'POST':
        form = ProductForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('product_list')  # Redirect after successful save
    else:
        form = ProductForm()  # Empty form for GET request

    return render(request, "product_form.html", {'form': form})

def product_update(request, pk):
    product=get_object_or_404(Product, pk=pk)
    form=ProductForm(request.POST or None, instance=product)
    if form.is_valid():
        form.save()
        return redirect('product_list')
    return render(request,"product_form.html",{'form':form})

def product_delete(request,pk):
    product=get_object_or_404(Product,pk=pk)
    if request.method=='POST':
        product.delete()
        return redirect('product_list')
    return render(request,"product_delete_confirm.html",{'product':product})

from django.db.models import Sum

def report(request):
    total_products = Product.objects.count()
    total_quantity = Product.objects.aggregate(total_quantity=Sum('quantity'))['total_quantity']
    total_value = Product.objects.aggregate(total_value=Sum('price'))['total_value']

    context = {
        'total_products': total_products,
        'total_quantity': total_quantity,
        'total_value': total_value
    }

    return render(request, 'report.html', context)'''
