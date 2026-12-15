
import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';

import { Vendor } from '../../models/vendor.model';
import { VendorRequest } from '../../models/vendor-request.model';

@Injectable({
  providedIn: 'root'
})
export class VendorService {

  private readonly apiUrl = 'http://localhost:8080/api/vendors';

  constructor(private http: HttpClient) {}

  getAllVendors(): Observable<Vendor[]> {
    return this.http.get<Vendor[]>(this.apiUrl);
  }

  getVendorById(id: number): Observable<Vendor> {
    return this.http.get<Vendor>(`${this.apiUrl}/${id}`);
  }

  createVendor(request: VendorRequest): Observable<Vendor> {
    return this.http.post<Vendor>(this.apiUrl, request);
  }

  updateVendor(
    id: number,
    request: VendorRequest
  ): Observable<Vendor> {
    return this.http.put<Vendor>(
      `${this.apiUrl}/${id}`,
      request
    );
  }

  updateVendorStatus(id: number, active: boolean): Observable<Vendor> {
  return this.http.patch<Vendor>(
    `${this.apiUrl}/${id}/status`,
    { active }
  );
}
}
