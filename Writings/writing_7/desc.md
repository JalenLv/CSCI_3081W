# CSCI 3081W -- Writing 7

> Archived from the Canvas assignment page
> <https://canvas.umn.edu/courses/579297/assignments/5550406>
>
> | | |
> |---|---|
> | **Due** | Mon Dec 7, 2026 2:15pm |
> | **Available** | after Dec 1, 2026 1:00pm |
> | **Points** | 20 |
> | **Submission** | 2 peer reviews through Project - Code Review 2 |

---

## Writing 7 - The Code Review

This assignment is tightly coupled to the [Project - Code Review 2](https://canvas.umn.edu/courses/579297/assignments/5532419) assignment.  You will submit this assignment as two separate peer code reviews.  Here is how to complete this assignment for each review:

**Step 1 - Understand the Code**

Read through the description.  Look at the branch and commits and try to understand the code changes that the individual made.

**Step 2 - Write the Review (You should write 2 brief reviews)**

Use the following format when writing the review.  This will be similar to reviewing a paper, however, we are applying to concepts to the code.

- Summary (3-4 sentence paragraph)
  - Provide a brief technical description of what the code is doing.  This forces you to try and understand the code.
- Review
  - Strengths (2-4 sentence paragraph)
    - Describe what you think the code does well.
  - Weaknesses (2-4 sentence paragraph)
    - Provide thoughts on what might need to be changed or clarified in the code.
    - Asking questions and pointing out places of confusion is helpful here.  It is not always obvious to the programmer what is clear and what is not clear.
    - **Important:** Be both respectful, kind, and helpful in your writing.  Remember that we are working together to make this project good.
  - Comments and Suggestions (A list of items)
    - Provide any additional comments or suggestions. (This could be a list of minor recommendations with line numbers)

### **Submission**

You will upload your 2 reviews as peer reviews through the [Project - Code Review 2](https://canvas.umn.edu/courses/579297/assignments/5532419) assignment.

### **Example Code Review**

Summary

This is a review of the Open Street Map (OSM) plugin implementation, which extends the GopherGIS system.  The code presented calls a web service to download XML data into a document that can be queried via the pugixml library.  The data from the web services is cached in the data directory to avoid downloading multiple times.  The plugin enables both the route and the building layers.  I will be reviewing the building layer, which is a separate class.  In this layer, when loaded, the code queries the OSM building data and uses it to create Mesh objects, which are then loaded into the scenes entity component system.

Strengths

The implementation appears to work and the code is documented and formatted well.  The use of an unordered_map vs a normal map makes sense because order doesn't matter in looking up a position, providing some optimization in look-up time.  The separation of the wall calculation and the roof calculation was helpful in reducing the complexity of the code.

Weaknesses

There are a few recommendations I would make to improve the code for re-usability, maintainability, and understanding.  One major concern is that there is near duplicate code for the first 20 lines for both the RouteLayer and the BuildingLayer where it downloads the data and parses the nodes.  This seems to be a great opportunity to create a shared object or function for code-reuse.  Second, I noticed that there were many places in the code where literal strings were used like "tag", "node", "k", and "nd".  This is also something that exists in both the RouteLayer and BuildingLayer.  If any of these are spelled incorrectly or we need to make a change, we would have to change it in multiple places.  Perhaps these should be constants in the class or across the classes that we can use as variables.  Finally, the roof calculation using the earcut library is very confusing.  Additional documentation here or a link to the underlying algorithms would help programmers understand what is going on here in the future.

Comments and Suggestions

- BuildingLayer.h
  - [Line 15](https://github.com/csci-3081-20-f26/GopherGIS/blob/17de855587cbb5678c16a2c510f595ee509e69e8/plugins/osm/BuildingLayer.h#L15) - Does this need to be a method?  Perhaps it can just be a function call in the BuildingLayer.cpp
- BuildingLayer.cpp
  - [Line 53](https://github.com/csci-3081-20-f26/GopherGIS/blob/17de855587cbb5678c16a2c510f595ee509e69e8/plugins/osm/BuildingLayer.cpp#L53) - We need more documentation here.  What is an earcut?  What happens in this method?
  - [Line 108](https://github.com/csci-3081-20-f26/GopherGIS/blob/17de855587cbb5678c16a2c510f595ee509e69e8/plugins/osm/BuildingLayer.cpp#L108) - Can we also store other metadata in the Mesh class?  We have the building levels, but maybe we could get the building name and address.  I imagine we would have to change the Mesh class.
  - [Line 114](https://github.com/csci-3081-20-f26/GopherGIS/blob/17de855587cbb5678c16a2c510f595ee509e69e8/plugins/osm/BuildingLayer.cpp#L114)- What is a ring?  More documentation would be helpful here.
  - [Line 177](https://github.com/csci-3081-20-f26/GopherGIS/blob/17de855587cbb5678c16a2c510f595ee509e69e8/plugins/osm/BuildingLayer.cpp#L177) - Can we use the Elevation here instead of 0 and building height?
  - etc..
