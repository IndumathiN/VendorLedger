
import { Component, OnInit, ChangeDetectorRef } from '@angular/core';
import { CommonModule } from '@angular/common';

import { VendorService } from '../../../../core/services/vendor.service';
import { Vendor } from '../../../../models/vendor.model';
import { RouterLink } from '@angular/router';

import { MatTableModule } from '@angular/material/table';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatTooltipModule } from '@angular/material/tooltip';
import { MatInputModule } from '@angular/material/input';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatPaginatorModule } from '@angular/material/paginator';
import { MatSortModule } from '@angular/material/sort';

import { MatTableDataSource } from '@angular/material/table';
import { MatPaginator } from '@angular/material/paginator';
import { MatSort } from '@angular/material/sort';
import { ViewChild, AfterViewInit } from '@angular/core';

import { MatDialog, MatDialogModule } from '@angular/material/dialog';
import { VendorDetailsComponent } from
  '../../components/vendor-details/vendor-details.component';

@Component({
  selector: 'app-vendor-list',
  standalone: true,
  imports: [CommonModule, RouterLink,MatTableModule,
  MatButtonModule,
  MatIconModule,
  MatInputModule,
  MatFormFieldModule,
  MatPaginatorModule,
  MatSortModule,
  MatDialogModule,
  MatTooltipModule],
  templateUrl: './vendor-list.component.html',
  styleUrl: './vendor-list.component.scss'
})
export class VendorListComponent implements OnInit,AfterViewInit  {

  vendors: Vendor[] = [];
  loading = false;
  errorMessage = '';
  displayedColumns: string[] = [
  'vendorId',
  'vendorName',
  'gstNumber',
  'phone',
  'place',
  'status',
  'actions'
];
dataSource = new MatTableDataSource<Vendor>([]);

@ViewChild(MatPaginator) paginator!: MatPaginator;
@ViewChild(MatSort) sort!: MatSort;
  constructor(
    private vendorService: VendorService,
    private cdr: ChangeDetectorRef,
    private dialog: MatDialog
  ) {
    this.dataSource.filterPredicate = (vendor, filter) => {

  const searchText = [
    vendor.vendorName,
    vendor.gstNumber,
    vendor.place
  ].join(' ').toLowerCase();

  return searchText.includes(filter);
};
  }

  ngOnInit(): void {
    this.loadVendors();
  }
  ngAfterViewInit(): void {
  this.dataSource.paginator = this.paginator;
  this.dataSource.sort = this.sort;
}
  loadVendors(): void {
    this.loading = true;
    this.errorMessage = '';

    this.vendorService.getAllVendors().subscribe({

      next: (data) => {
        console.log('Vendors loaded:', data);

        this.vendors = data;
        this.dataSource.data = data;
        this.loading = false;

        // Notify Angular that the view needs updating
        this.cdr.markForCheck();
      },

      error: (error) => {
        console.error('Error loading vendors:', error);

        this.errorMessage = 'Unable to load vendors. Please try again.';
        this.loading = false;

        this.cdr.markForCheck();
      }
    });
  }

  applyFilter(event: Event): void {
  const filterValue = (event.target as HTMLInputElement).value;

  this.dataSource.filter = filterValue.trim().toLowerCase();

  if (this.dataSource.paginator) {
    this.dataSource.paginator.firstPage();
  }
}

viewVendor(vendorId: number): void {
  this.dialog.open(VendorDetailsComponent, {
    width: '550px',
    maxWidth: '95vw',
    data: { vendorId }
  });
}

toggleVendorStatus(vendor: Vendor): void {

  const action = vendor.active ? 'deactivate' : 'activate';

  const confirmed = window.confirm(
    `Are you sure you want to ${action} ${vendor.vendorName}?`
  );

  if (!confirmed) {
    return;
  }

  this.vendorService.updateVendorStatus(
    vendor.vendorId,
    !vendor.active
  ).subscribe({
    next: (updatedVendor) => {

      const index = this.vendors.findIndex(
        v => v.vendorId === updatedVendor.vendorId
      );

      if (index !== -1) {
        this.vendors[index] = updatedVendor;
      }

      this.dataSource.data = [...this.vendors];

      this.cdr.markForCheck();
    },

    error: (error) => {
      console.error('Unable to update vendor status:', error);
      alert('Unable to update vendor status. Please try again.');
    }
  });
}
}
