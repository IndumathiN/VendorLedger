
import { Routes } from '@angular/router';
import { MainLayoutComponent } from './core/layout/main-layout/main-layout.component';

export const routes: Routes = [

  {
    path: '',
    component: MainLayoutComponent,
    children: [

      {
        path: 'dashboard',
        loadComponent: () =>
          import('./features/dashboard/dashboard.component')
            .then(m => m.DashboardComponent)
      },

      {
        path: 'vendors',
        loadComponent: () =>
          import('./features/vendors/pages/vendor-list/vendor-list.component')
            .then(m => m.VendorListComponent)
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
      },

      {
        path: '',
        redirectTo: 'dashboard',
        pathMatch: 'full'
      },
      {
        path: 'bills',
        loadComponent: () =>
          import('./features/bills/components/bill-list/bill-list.component')
            .then(m => m.BillListComponent)
      }

    ]
  },

  {
    path: '**',
    redirectTo: 'dashboard'
  }

];
