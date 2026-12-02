#ifndef STOCK_H
#define STOCK_H

#include "Subject.h"
#include <string>

/**
 * Stock class - Concrete Subject implementation
 * Represents a stock that can have its price changed and notifies observers
 */
class Stock : public Subject {
private:
    std::string symbol;
    double currentPrice;
    
public:
    /**
     * Constructor
     * @param symbol Stock symbol (e.g., "AAPL", "TSLA")
     * @param initialPrice Starting price of the stock
     */
    Stock(const std::string& symbol, double initialPrice);
    
    /**
     * Destructor
     */
    ~Stock();
    
    /**
     * Manually change the stock price (for demonstration)
     * @param newPrice The new price to set
     */
    void setPrice(double newPrice);
    
    /**
     * Get current stock price
     * @return Current price
     */
    double getCurrentPrice() const;
    
    /**
     * Get stock symbol
     * @return Stock symbol
     */
    std::string getSymbol() const;
};

#endif // STOCK_H