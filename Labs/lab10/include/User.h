#ifndef USER_H
#define USER_H

#include "Observer.h"
#include <string>
#include <map>
#include <iostream>
#include <iomanip>

/**
 * User class - Concrete Observer implementation
 * Represents a user who monitors stocks and gets notified when prices drop below thresholds
 */
class User : public Observer {
private:
    std::string userName;
    std::map<std::string, double> alertThresholds; // stockSymbol -> threshold price

public:
    /**
     * Constructor
     * @param name User's name
     */
    explicit User(const std::string& name);
    
    /**
     * Set an alert threshold for a specific stock
     * @param stockSymbol Stock symbol to monitor
     * @param threshold Price threshold below which to trigger alert
     */
    void setAlertThreshold(const std::string& stockSymbol, double threshold);
    
    /**
     * Get the threshold for a specific stock
     * @param stockSymbol Stock symbol
     * @return Threshold price, or -1 if no threshold set
     */
    double getThreshold(const std::string& stockSymbol) const;
    
    /**
     * Check if user has an alert set for a stock
     * @param stockSymbol Stock symbol
     * @return True if alert is set
     */
    bool hasAlert(const std::string& stockSymbol) const;
    
    // Observer interface implementation
    void update(const std::string& stockSymbol, double currentPrice) override;
    std::string getName() const override;
};

#endif // USER_H