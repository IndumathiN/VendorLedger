import { Routes } from '@angular/router';

export const routes: Routes = [
  {
    path: 'vendors',
    loadComponent: () =>
      import('./features/vendors/pages/vendor-list/vendor-list.component')
        .then(m => m.VendorListComponent)
  },
  {
    path: '',
    redirectTo: 'vendors',
    pathMatch: 'full'
  },

{
  path: 'vendors/new',
  loadComponent: () =>
    import('./features/vendors/components/vendor-form/vendor-form.component')
      .then(m => m.VendorFormComponent)
},
{
  path: 'vendors/edit/:id',
  loadComponent: () =>
    import('./features/vendors/components/vendor-form/vendor-form.component')
      .then(m => m.VendorFormComponent)
}

];