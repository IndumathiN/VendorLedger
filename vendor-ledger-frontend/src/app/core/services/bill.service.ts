import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { Bill } from '../../models/bill.model';

@Injectable({
  providedIn: 'root'
})
export class BillService {

  private readonly apiUrl = 'http://localhost:8080/api/bills';

  constructor(private http: HttpClient) {}

  getAllBills(): Observable<Bill[]> {
    return this.http.get<Bill[]>(this.apiUrl);
  }

  getBillById(billId: number): Observable<Bill> {
    return this.http.get<Bill>(`${this.apiUrl}/${billId}`);
  }

  getBillsByVendor(vendorId: number): Observable<Bill[]> {
    return this.http.get<Bill[]>(
      `${this.apiUrl}/vendor/${vendorId}`
    );
  }

  getBillFile(billId: number): Observable<Blob> {
    return this.http.get(
      `${this.apiUrl}/${billId}/file`,
      { responseType: 'blob' }
    );
  }
}