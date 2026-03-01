from django.shortcuts import get_object_or_404, redirect, render
from django.views import View
from django.contrib import messages
from django.views.generic import ListView, TemplateView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.db.models import Sum, Count, F, Q
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponse
from .forms import CustomCreationForm, MaintenanceLogForm
import csv

from .models import Asset, MaintenanceLog
from .mixins import ManagerOrAdminRequiredMixin


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = "assets/dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        total_cost = Asset.objects.aggregate(total=Sum('cost'))['total'] or 0
        context['total_asset_value'] = total_cost
        context['assets_by_type'] = Asset.objects.values('asset_type').annotate(count=Count('id'))
        return context

# Part 1: Pagination - display 5 assets per page
class AssetListView(LoginRequiredMixin, ListView):
    model = Asset
    template_name = "assets/asset_list.html"
    context_object_name = "assets"
    paginate_by = 5 

    def get_queryset(self):
        queryset = Asset.objects.select_related('assigned_to').all()
        asset_type = self.request.GET.get('asset_type')
        search_query = self.request.GET.get('search')
        if asset_type:
            queryset = queryset.filter(asset_type=asset_type)
        if search_query:
            queryset = queryset.filter(
                Q(name__icontains=search_query) | 
                Q(assigned_to__username__icontains=search_query)
            )
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['asset_types'] = Asset.ASSET_TYPES
        return context
    
class AssetCreateView(ManagerOrAdminRequiredMixin, CreateView):
    model = Asset
    template_name = "assets/asset_form.html"
    fields = ['name', 'asset_type', 'cost', 'assigned_to']
    success_url = reverse_lazy('asset-list')

    def form_valid(self, form):
        print(f"Creating asset: {form.instance.name}")
        return super().form_valid(form)

class AssetUpdateView(ManagerOrAdminRequiredMixin, UpdateView):
    model = Asset
    template_name = 'assets/asset_form.html'
    fields = ['name', 'asset_type', 'cost', 'assigned_to']
    success_url = reverse_lazy('asset-list')

class AssetDeleteView(ManagerOrAdminRequiredMixin, DeleteView):
    model = Asset
    template_name = 'assets/asset_confirm_delete.html'
    success_url = reverse_lazy('asset-list')

class AssetHistoryView(ManagerOrAdminRequiredMixin, ListView):
    template_name = "assets/asset_history.html"
    context_object_name = "history_records"

    def get_queryset(self):
        asset = get_object_or_404(Asset, pk=self.kwargs['pk'])
        return asset.history.all()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['asset'] = get_object_or_404(Asset, pk=self.kwargs['pk'])
        return context

class AssetRevertView(ManagerOrAdminRequiredMixin, View):
    def post(self, request, pk, history_id):
        asset = get_object_or_404(Asset, pk=pk)
        historical_record = get_object_or_404(asset.history.model, history_id=history_id)
        historical_record.instance.save()
        messages.success(request, f"Asset successfully reverted to state from {historical_record.history_date}.")
        return redirect('asset-history', pk=pk)

class SignUpView(ManagerOrAdminRequiredMixin, CreateView):
    form_class = CustomCreationForm
    template_name = 'registration/register.html'
    success_url = reverse_lazy('dashboard')


# Part 2: Asset Detail & Maintenance Log Views
class AssetDetailView(LoginRequiredMixin, TemplateView):
    template_name = 'assets/asset_detail.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        asset = get_object_or_404(Asset, pk=self.kwargs['pk'])
        context['asset'] = asset
        context['maintenance_logs'] = asset.maintenance_logs.order_by('-service_date')
        return context


class MaintenanceLogCreateView(LoginRequiredMixin, CreateView):
    model = MaintenanceLog
    template_name = 'assets/maintenance_form.html'
    form_class = MaintenanceLogForm

    def form_valid(self, form):
        form.instance.asset = get_object_or_404(Asset, pk=self.kwargs['pk'])
        messages.success(self.request, "Maintenance record added successfully.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('asset-detail', kwargs={'pk': self.kwargs['pk']})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['asset'] = get_object_or_404(Asset, pk=self.kwargs['pk'])
        return context


# Part 3: CSV Export
def export_assets_csv(request):
    if not request.user.is_manager_or_admin:
        from django.http import HttpResponseForbidden
        return HttpResponseForbidden("You do not have permission to export data.")
    """Generates and downloads a CSV file of all assets."""
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="asset_report.csv"'
    writer = csv.writer(response)
    writer.writerow(['Asset Name', 'Type', 'Cost', 'Assigned User'])
    assets = Asset.objects.select_related('assigned_to').all()
    for asset in assets:
        writer.writerow([
            asset.name,
            asset.get_asset_type_display(),
            asset.cost,
            asset.assigned_to.username if asset.assigned_to else 'Unassigned',
        ])
    return response
