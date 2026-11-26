package com.portfolio.tracker.model;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

/** A company or index that can be held or traded. */
@Entity
@Table(name = "stock")
public class Stock {

    @Id
    @Column(name = "symbol", length = 20)
    private String symbol;

    @NotBlank
    @Size(max = 100)
    @Column(name = "company_name")
    private String companyName;

    @NotBlank
    @Size(max = 10)
    @Column(name = "exchange_code")
    private String exchangeCode;

    @Size(max = 50)
    @Column(name = "sector")
    private String sector;

    public Stock() {
    }

    public String getSymbol() {
        return symbol;
    }

    public void setSymbol(String symbol) {
        this.symbol = symbol;
    }

    public String getCompanyName() {
        return companyName;
    }

    public void setCompanyName(String companyName) {
        this.companyName = companyName;
    }

    public String getExchangeCode() {
        return exchangeCode;
    }

    public void setExchangeCode(String exchangeCode) {
        this.exchangeCode = exchangeCode;
    }

    public String getSector() {
        return sector;
    }

    public void setSector(String sector) {
        this.sector = sector;
    }
}
