# Lab 10: Observer Pattern Lab

## What you will do

You're building a stock monitoring system where:
- **Stocks** can change price
- **Users** want alerts when prices drop below their thresholds
- **NotificationPanel** logs all price changes
- When a stock price changes, ALL watchers get notified automatically

## Pattern Components

- **Subject**: The thing being watched (Stock)
- **Observer**: The thing that wants to be notified (User, NotificationPanel)
- **update()**: The method called when something changes
- **addObserver()**: How to start watching
- **removeObserver()**: How to stop watching

For this lab, you will be implementing the UML diagram below.

<p align="center"> <img src="UML.png" alt="UML Lab-05" width="100%"> </p>
<br>

## Milestones

### Milestone 0: Getting started

#### Step 0.1 - Connect to the CSE lab machines

##### Option 1: Physically log in to the CSE machine

Since you should be attending your lab section in person, and you happen to be sitting in front of a lab machine, take a look at that big keyboard, mouse, and monitor taking up all the desk space. Hit that keyboard or boot up that machine, and use that for your lab work! Your `x500` and password should allow you to directly access your personal desktop and files. 

##### Option 2: SSH into CSE lab machines and enable X11 forwarding

By this point, many of you have probably figured out how to SSH into the CSE machine to complete your previous labs. However, you may not be aware that you can actually run graphical windows that are processed and compiled on the lab machine, but are viewable on your local machine. This is relatively simple to do in a terminal. 

```bash
ssh -Y -A x500@csel-kh1250-01.cselabs.umn.edu
```

##### Secret Option 3: Attempt compiling on your personal machine

You should be able to get this application compiled and running on your personal machine. However, you will need to ensure you have all the depedencies installed.


#### Step 0.2 - Clone repo and compile

Next you'll need to clone the repo. 

You should either clone it from an IDE with GitHub integration, or cloning it using SSH, which is available under the **Code** button by switching from the HTTPS tab to the SSH tab. You are also able to get the files by downloading the zip, but doing so will make you unable to get or push any changes to the repository without additional effort.

If cloning it via SSH, it would look like

```bash
git clone git@github.com:csci-3081-20-f26/your-repository-name-here.git
```

#### Compile the program

After implementing each milestone, run make
   ```bash
   make clean
   make
   make run
   ```
You may get warnings when you try to compile, but that is alright.

**Make sure you check in with a TA after completing milestone #5 to leave the lab early, or check in with a TA at the end of lab.**

### Milestone 1: `src/Subject.cpp` - Addings Observers
Implement:
- `addObserver()` - Add an observer to the observers vector



**Test**: Make sure you see 3 stocks with 3 observers each.
```
Registered observers:
  AAPL: 3 observers
  TSLA: 3 observers
  GOOGL: 3 observers
```
The program will start the live simulation but no notifications will appear yet.

### Milestone 2: `src/Subject.cpp` + `src/Stock.cpp` - Price Notifications
Implement:
- `notifyObservers()` - Loop through all observers and call their update() method (we won't be able to test this until Milestone 3)
- `setPrice()` - Update the stock price and notify all observers

**Test**: You should now see notifications appearing like:
```
--- Update #1 ---
Setting AAPL price to $193.78
AAPL current price is now $193.78
```
But no user alerts will show yet (just NotificationPanel updates).

### Milestone 3: `src/User.cpp` - User Alerts
Implement:
- `update()` - Check if the new price triggers your alert threshold

**Test**: Users should now show alerts when prices drop below thresholds:
```
--- Update #2 ---
Setting TSLA price to $181.50
  [ALERT - Charlie] TSLA dropped to $181.50 (threshold: $190.00)
TSLA current price is now $181.50
```

### Milestone 4: `src/NotificationPanel.cpp` - Display Updates
Implement:
- `update()` - Add the price change to your notification list

**Test 1**: Every update should now have a [NOTIFICATION PANEL]:
```
--- Update #1 ---
Setting GOOGL price to $2543.99
[NOTIFICATION PANEL] GOOGL price updated to $2543.99
GOOGL current price is now $2543.99
```
**Test 2**: Every 10 updates, the notification panel should display its log:
```
--- Notification Panel Status ---
==================================================
            NOTIFICATION PANEL            
==================================================
SYMBOL  PRICE     MESSAGE
--------------------------------------------------
AAPL    $145.32   Price updated
TSLA    $175.50   Price updated
...
```

### Milestone 5: `src/Subject.cpp` - Removing Observers
Implement:
- `removeObserver()` - Find and remove an observer from the vector

**Test**: After update #5, you should see:
```
=== Removing Alice from AAPL observers ===
Alice removed from AAPL. Now 2 observers.
```
And Alice should stop getting AAPL notifications (but still get TSLA alerts).


## When working correctly, you should see:
```
Created stocks:
  AAPL: $150
  TSLA: $200
  GOOGL: $2500
Created users: Alice, Bob, Charlie, and a NotificationPanel

[Alice] Alert set for AAPL at $140.00
[Alice] Alert set for TSLA at $180.00
[Bob] Alert set for AAPL at $130.00
[Bob] Alert set for GOOGL at $2400.00
[Charlie] Alert set for TSLA at $190.00
[Charlie] Alert set for GOOGL at $2450.00

Registered observers:
  AAPL: 3 observers
  TSLA: 3 observers
  GOOGL: 3 observers

=== Live Stock Price Simulation ===
Watch the Observer pattern in action! (Press Ctrl+C to stop)


--- Update #1 ---
Setting TSLA price to $226.78
[NOTIFICATION PANEL] TSLA price updated to $226.78
TSLA current price is now $226.78

--- Update #2 ---
Setting TSLA price to $169.48
  [ALERT - Alice] TSLA dropped to $169.48 (threshold: $180.00)
  [ALERT - Charlie] TSLA dropped to $169.48 (threshold: $190.00)
[NOTIFICATION PANEL] TSLA price updated to $169.48
TSLA current price is now $169.48

...

--- Update #10 ---
Setting TSLA price to $160.53
  [ALERT - Alice] TSLA dropped to $160.53 (threshold: $180.00)
  [ALERT - Charlie] TSLA dropped to $160.53 (threshold: $190.00)
[NOTIFICATION PANEL] TSLA price updated to $160.53
TSLA current price is now $160.53

--- Notification Panel Status ---

==================================================
            NOTIFICATION PANEL            
==================================================
SYMBOL  PRICE     MESSAGE
--------------------------------------------------
TSLA    $226.78   Price updated
TSLA    $169.48   Price updated
GOOGL   $2627.71  Price updated
GOOGL   $2648.16  Price updated
AAPL    $167.64   Price updated
GOOGL   $2431.20  Price updated
GOOGL   $2501.93  Price updated
GOOGL   $2317.05  Price updated
AAPL    $148.92   Price updated
TSLA    $160.53   Price updated
==================================================
```

## Observer Pattern Benefits

1. Stock doesn't need to know what specific observers do (Loose Coupling)
2. Observers can be added/removed at runtime
3. One price change notifies multiple observers

## Implementation Hints

- Use simple `for` loops with integer indices
- Check for `nullptr` before using pointers
- Use `observers.size()` to get the vector size
- Use `observers.push_back()` to add items
- Use `observers.erase(observers.begin() + i)` to remove items
    - Make sure to `break` once we find the observer to erase!
- The `update()` method gets called automatically when prices change

## Tips

- Start small - implement one method at a time
- Compile and test after each method
- Read the TODO comments carefully
- Ask for help if you get stuck!

