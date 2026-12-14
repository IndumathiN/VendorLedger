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
  }
];