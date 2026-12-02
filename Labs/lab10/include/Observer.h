#ifndef OBSERVER_H
#define OBSERVER_H

#include <string>

/**
 * Observer interface - defines the contract for all observers
 * This is the key component of the Observer pattern
 */
class Observer {
public:
    virtual ~Observer() = default;
    
    /**
     * Called when the subject's state changes
     * @param stockSymbol The symbol of the stock that changed
     * @param currentPrice The new price of the stock
     */
    virtual void update(const std::string& stockSymbol, double currentPrice) = 0;
    
    /**
     * Get a unique identifier for this observer
     * @return Observer's name/ID
     */
    virtual std::string getName() const = 0;
};

#endif // OBSERVER_H