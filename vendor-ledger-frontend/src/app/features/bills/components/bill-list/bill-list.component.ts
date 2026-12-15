import { Component, OnInit, AfterViewInit, ViewChild, ChangeDetectorRef } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterLink } from '@angular/router';

import { MatTableDataSource, MatTableModule } from '@angular/material/table';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatInputModule } from '@angular/material/input';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatPaginator, MatPaginatorModule } from '@angular/material/paginator';
import { MatSort, MatSortModule } from '@angular/material/sort';

import { Bill } from '../../../../models/bill.model';
import { BillService } from '../../../../core/services/bill.service';

import { MatDialog, MatDialogModule } from '@angular/material/dialog';
import { BillPreviewComponent } from '../bill-preview/bill-preview.component';
import { MatTooltipModule } from '@angular/material/tooltip';
@Component({
  selector: 'app-bill-list',
  standalone: true,
  imports: [
    CommonModule,
    RouterLink,
    MatTableModule,
    MatButtonModule,
    MatIconModule,
    MatInputModule,
    MatFormFieldModule,
    MatPaginatorModule,
    MatSortModule
  ],
  templateUrl: './bill-list.component.html',
  styleUrl: './bill-list.component.scss'
})
export class BillListComponent implements OnInit, AfterViewInit {

  displayedColumns: string[] = [
    'billId',
    'vendorName',
    'invoiceNumber',
    'billDate',
    'totalAmount',
    'status',
    'actions'
  ];

  dataSource = new MatTableDataSource<Bill>([]);

  loading = false;
  errorMessage = '';

  @ViewChild(MatPaginator) paginator!: MatPaginator;
  @ViewChild(MatSort) sort!: MatSort;

  constructor(
    private billService: BillService,
    private cdr: ChangeDetectorRef,
    private dialog: MatDialog
  ) {}

  ngOnInit(): void {
    this.loadBills();

    this.dataSource.filterPredicate = (bill, filter) => {
      const searchText = `
        ${bill.billId}
        ${bill.vendorName}
        ${bill.invoiceNumber ?? ''}
        ${bill.status}
      `.toLowerCase();

      return searchText.includes(filter);
    };
  }

  ngAfterViewInit(): void {
    this.dataSource.paginator = this.paginator;
    this.dataSource.sort = this.sort;
  }

  loadBills(): void {
    this.loading = true;
    this.errorMessage = '';

    this.billService.getAllBills().subscribe({
      next: (data) => {
        this.dataSource.data = data;
        this.loading = false;
        this.cdr.markForCheck();
      },
      error: (error) => {
        console.error('Error loading bills:', error);
        this.errorMessage = 'Unable to load bills. Please try again.';
        this.loading = false;
        this.cdr.markForCheck();
      }
    });
  }

  applyFilter(event: Event): void {
    const filterValue =
      (event.target as HTMLInputElement).value.trim().toLowerCase();

    this.dataSource.filter = filterValue;

    if (this.dataSource.paginator) {
      this.dataSource.paginator.firstPage();
    }
  }

  previewBill(bill: Bill): void {
  this.dialog.open(BillPreviewComponent, {
    width: '900px',
    maxWidth: '95vw',
    height: '90vh',
    data: {
      billId: bill.billId,
      filename: bill.originalFilename
    //   filename: bill.invoiceNumber || `Bill-${bill.billId}`
    }
  });
}
}