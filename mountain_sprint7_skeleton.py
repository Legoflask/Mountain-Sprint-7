from math import comb
import pydoc
import sys
from tempfile import SpooledTemporaryFile
from tkinter import CENTER
from PyQt5 import QtWidgets as qtw
from PyQt5 import QtGui     as qtg
from PyQt5 import QtCore    as qtc
import numpy as np
from turtle import color
from optparse import Values
import pyodbc
import copy

class mainWindow(qtw.QMainWindow):
    # This initializer function will execute when an object based on mainWindow is created.
    # Inside this class, self refers to QtWidgets.QMainWindow which is the top level window.
    def __init__(self):
        super().__init__()
        
        # Variables to store canvas dimentions and related data
        print(chr(27) + "[2J")
        self.n_rows     = 0
        self.n_columns  = 0
        self.grid_data = []
        self.water_data = {}

        # Create a variable that should be used by the anumation's
        # outer-loop, to determine when it should stop. 
        # We create this variable outside the animate() function,
        # so that the variable can also be targeted
        # by other functions in upcoming sprints.
        self.continue_animating = False

        # Set window title and position
        self.setWindowTitle('My Mountain')
        self.setWindowIcon(qtg.QIcon('./mountain.png'))

        # Create a QComboBox called comboBox, that contains
        # the input file names.
        self.combobox = qtw.QComboBox(self)
        self.combobox.addItems(['Small','Medium','Large','Trivial'])

        # Create label1 and set its initial image. This label will later 
        # be used to display the canvas. You can use any image of a mountain. 
        self.label1 = qtw.QLabel()
        self.label1.setPixmap(qtg.QPixmap('mountain.png'))

        # In order to extract mouse click coordinates on the label's image,
        # pin it to the top left corner of the window and prevent scaling
        self.label1.setAlignment(qtc.Qt.AlignTop)
        self.label1.setAlignment(qtc.Qt.AlignLeft)
        self.label1.setScaledContents(False)

        # Create label2 to display messages to the user. Set its default
        # text to 'Please wait' and execute its hide() function so that
        # it is not visible when the program starts.
        self.label2 = qtw.QLabel(self)
        self.label2.setText('Please wait')
        self.label2.hide()

        # Buttons
        # Create a button called loadCanvas_btn. Set its text to 'Display Canvas'.
        # Set its clicked event to execute the loadCanvas function.
        self.button1 = qtw.QPushButton('Display Canvas',clicked=self.loadCanvas)
        # Create a button called loadDb_btn. Set its text to 'Load DB'.
        # Set its clicked event to execute the loadDb function.
        self.loadDb_btn = qtw.QPushButton('Load DB',clicked=self.loadDb)
        # Create a button called animate_btn. Set its text to 'Animate Flow'.
        # Set its clicked event to execute the animate() function.
        self.animate_btn = qtw.QPushButton('Animate Flow',clicked=self.animate) 

        # Create a small 10x10 pixel canvas which will later be resized (based on the
        # input file's dimentions). Once the user selected an input file, this canvas
        # will replace label1's mountain image
        self.canvas = qtg.QPixmap(10, 10)        

        # (Extend the previous  to include your
        #                  self.animate_btn button in your layout)
        # Create and show() layouts that would display label1 (the mountain image),
        # the comboBox, label2 (hidden), loadCanvas_btn, loadDb_btn and animate_btn.
        hlayout = qtw.QHBoxLayout()
        vlayoutimg = qtw.QVBoxLayout()
        vlayoutint = qtw.QVBoxLayout()

        vlayoutimg.addWidget(self.label1)
        hlayout.addLayout(vlayoutimg)

        vlayoutint.addWidget(self.combobox)
        vlayoutint.addWidget(self.label2)
        vlayoutint.addWidget(self.button1)
        vlayoutint.addWidget(self.loadDb_btn)
        vlayoutint.addWidget(self.animate_btn)

        hlayout.addLayout(vlayoutint)
        wid = qtw.QWidget(self)
        self.setCentralWidget(wid)
        wid.setLayout(hlayout)

        self.show()
        self.show()

    # ---------------------------------------------------------------
    # This is the end of the mainWindow class's initializer function.
    # Following are other class functions that are part of the
    # mainWindow class, that are used after the mainWindow object has
    # been initialized.
    # ---------------------------------------------------------------

    def loadDb(self):
        # Toggle controls visibility
        self.hideControls()
        self.repaint()
        self.color = []
        self.output = np.array([])
        self.dictcol = {}
        global rc

        # Extract the selected text from comboBox into a variable 
        # called comboText and use it to read the relevant text input file
        comboText = self.combobox.currentText()
        if comboText == 'Large':
            file = open('large.txt','r')
        elif comboText == 'Medium':
            file = open('medium.txt','r')
        elif comboText == 'Small':
            file = open('small.txt','r')
        elif comboText == 'Trivial':
            file = open('trivial.txt','r')

        # Extract the values of line-1 into self.n_rows and self.n_columns
        rc = file.readline()
        rc = rc.replace(' ',',')
        rc = rc.split(',')
        self.n_columns = int(rc[0])
        self.n_rows = int(rc[1])

        # Extract the values of line-2 into a two-dimensional list 
        # called self.grid_data
        # Important! Make sure each value is stored as a valid float
        line = file.readline()
        line = line.replace(' ',',')
        line = line.split(',')
        line = [float(x) for x in line]
        self.grid_data = np.array(line)
        self.grid_data = self.grid_data.reshape(self.n_columns,self.n_rows)

        # Prepare items that can be used to lookup/compile the color
        # of each data_point when it is plotted.
        # These colors must be based on the data_point's elevation which
        # is stored in self.grid_data
        line.sort()
        lnout = 0
        for x in line:
            if x not in self.output:
                self.output = np.append(self.output,x)
                lnout += 1
        
        colorperc = 0

        for i in range(0,lnout):
            perc = (i/lnout)*100
            colorperc = (255*perc)/100
            self.color.append(colorperc)
        
        for i in range(0,lnout):
            self.dictcol[self.output[i]] = self.color[i]

        # Create a connection (called connection) to your MountainDB
        # Please change the connection at "DBQ =" from "C:" until before "\Mount..." in order for the app program to work
        # It should be changed to the path where the file is stored on your device
        connection = pyodbc.connect(r'DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};'r'DBQ= C:\School Work\Year 1\Mountain Sprint-7\Mountain.accdb;')
        
        # Write the meta data of the text input file to the Files table - if such
        # record does not already exist (perhaps it was created during previous
        # executions of the app).
        # Start by testing to see if such record already exist. Do this by 
        # trying to read a record from the Files table where File_name contains the same
        # value as comboText. 
        cursor = connection.cursor()
        query = 'SELECT File_Name FROM File WHERE File_Name = ?'
        cursor.execute(query,comboText)
        file_record = cursor.fetchone()

        # If the record could not be read from the Files table, try to write the file meta
        # data to the Files table - as well as the elevations and color values to the
        # DataPoints table.
        if file_record is None:
            try:
                # Insert the record into the Files table. You don't have to pass a
                # value for File_id, since that column is auto generated by the database.
                ins = [comboText,self.n_columns,self.n_rows]
                cursor.execute('INSERT INTO File (File_Name, File_n_Columns, File_n_Rows) Values (?,?,?)', ins)
                connection.commit()

                # Extract and store the auto generated File_id, since we need to add it
                # to the DataPoints records as a foreign key. 
                result = cursor.execute('SELECT * FROM File WHERE File_Name = ?', comboText)
                for row in result:
                    File_ID = row.File_ID
                
                # Insert Grid_Points records. Start by creating a loop that will 
                # execute X number of times - where X is equal to the number of
                # elevation values in the text file.
                for i in range(0,self.n_columns):
                    # Extract the data point elevation
                    # Compile the data point's color
                    for k in range(0,self.n_rows):
                        base_color = self.dictcol[self.grid_data[i][k]]
                        elevation = self.grid_data[i][k]
                    
                    # Insert the DataPoints record for the current elevation and color value
                    # in the loop. You don't have to pass a value for DataPoint_id, since
                    # that column is auto generated by the database.
                        query  = 'INSERT INTO DataPoints(DataPoint_Elevation, DataPoint_Base_Color, File_ID) Values (?,?,?)'
                        params = [elevation,base_color,File_ID]
                        cursor.execute(query, params)


                # Commit the transaction if all went well, else undo.
                connection.commit()
            except Exception as ex:
                print('Exception Message: '+ str(ex))
                connection.rollback()

        # Terminate the connection to your database.
        connection = None

        # Toggle controls visibility
        self.showControls()

    def loadCanvas(self):
        # Clear self.grid_data for newly selected map
        self.grid_data = []
        
        # Toggle controls visibility
        self.hideControls()
        self.repaint()
        self.color = []
        self.output = np.array([])
        self.dictcol = {}
        global rc

        # Extract the selected text from comboBox into a variable 
        # called comboText
        comboText = self.combobox.currentText()

        # Create a connection (called connection) to your MountainDB
        # Please change the connection at "DBQ =" from "C:" until before "\Mount..." in order for the app program to work
        # It should be changed to the path where the file is stored on your device
        connection = pyodbc.connect(r'DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};'r'DBQ= C:\School Work\Year 1\Mountain Sprint-7\Mountain.accdb;')

        # Read the record in the Files table where File_name has the same
        # value as comboText
        cursor = connection.cursor()
        query = 'SELECT * FROM File WHERE File_Name = ?'
        cursor.execute(query,comboText)
        file_record = cursor.fetchone()

        # Extract the value of File_id from the record - into an integer variable 
        # called file_id.
        # You should use this as filter value when you read the DataPoints records.
        result = cursor.execute('SELECT * FROM File WHERE File_Name = ?', comboText)
        for row in result:
            File_ID = row.File_ID

        # Extract the valies of self.n_rows and self.n_columns from the record.
        # Convert the values to integers before storing them in the variables.
        result = cursor.execute('SELECT * FROM File WHERE File_Name = ?', comboText)
        for row in result:
            self.n_columns = row.File_n_Columns
            self.n_rows = row.File_n_Rows

        # Read the DataPoints records associated with the Files record you read above.
        # Remember to filter the records based on the foreign key: File_id = file_id
        # Remember to order the records based on the primary key: DataPoint_id
        query = 'SELECT * FROM DataPoints WHERE File_ID = ? ORDER BY DataPoint_ID'
        cursor.execute(query,File_ID)
        dataPoint_records = cursor.fetchall()

        # Load self.grid_data
        sublist = []
        random = np.array([], object)
        # Create a loop that will iterate over all the DataPoints records you read 
        i = 0
        for record in dataPoint_records:
            # Create a DataPoint object and populate its variables with the
            # values from the current record in the loop.
            # Ensure that you convert the elevation to a float and the color to a string
            elevation = record[1]
            base_color = record[2]
            dpObj = DataPoint(elevation , base_color)
            # Append the object to the sublist
            sublist.append(dpObj)
            # If the sublist reached the required size, append
            # it to grid_data and create a new empty sublist
            if(((i+1) % self.n_columns) == 0):
                random = np.append(random,sublist)
                sublist = []
            i = i + 1
        
        self.grid_data = np.array(random)
        self.grid_data = self.grid_data.reshape(self.n_columns,self.n_rows)

        # Resize the canvas based on the values in n_columns and n_rows
        # and set the canvas as the new image for label1
        self.label1 = qtw.QLabel()
        canvas = qtg.QPixmap(self.n_rows,self.n_columns)
        self.label1.setPixmap(canvas)

        hlayout = qtw.QHBoxLayout()
        vlayoutimg = qtw.QVBoxLayout()
        vlayoutint = qtw.QVBoxLayout()

        vlayoutimg.addWidget(self.label1)
        hlayout.addLayout(vlayoutimg)

        vlayoutint.addWidget(self.combobox)
        vlayoutint.addWidget(self.label2)
        vlayoutint.addWidget(self.button1)
        vlayoutint.addWidget(self.loadDb_btn)
        vlayoutint.addWidget(self.animate_btn)

        hlayout.addLayout(vlayoutint)
        wid = qtw.QWidget(self)
        self.setCentralWidget(wid)
        wid.setLayout(hlayout)

        # Link a painter to label1's image and plot the grid points. 
        self.painter = qtg.QPainter(self.label1.pixmap())
        self.pen = self.painter.pen()
        for i in range(0, self.n_columns):
            for k in range(0, self.n_rows):
                # Plot the point by extracting its base_color value
                # from the object stored in self.grid_data
                color = int(self.grid_data[i][k].base_color)
                self.pen.setColor(qtg.QColor(color,color,color))
                self.painter.setPen(self.pen)
                self.painter.drawPoint(i, k)
        self.painter.end()

        # Toggle controls visibility
        self.showControls()

    # Functions to disable/hide and enable/show controls
    def hideControls(self):
        # Disable comboBox
        self.combobox.setEnabled(False)
        # Show label2
        self.label2.show()
        # Disable loadCanvas_btn
        self.button1.setEnabled(False)
        # Disable loadDb_btn
        self.loadDb_btn.setEnabled(False)
        # Disable animate_btn
        self.animate_btn.setEnabled(False)
    
    def showControls(self):
        # Enable comboBox
        self.combobox.setEnabled(True)
        # Hide label2
        self.label2.hide()
        # Enable loadCanvas_btn
        self.button1.setEnabled(True)
        # Enable loadDb_btn
        self.loadDb_btn.setEnabled(True)
        # Enable animate_btn
        self.animate_btn.setEnabled(True)
    
    # Add one level of water to the data_point that got clicked,
    # as well as to a square of data_points surrounding it 
    # (10 data_points from the clicked data_point in up, down, 
    # left and right directions).
    # Limit the square to the canvas area (stay within the canvas
    # borders: self.n_columns and self.n_rows)
    def mousePressEvent(self, event):
        if event.button() == qtc.Qt.LeftButton:
            # Get the canvas's clicked x and y coordinates.
            # If you use event.x() and event.y(), you get the
            # coordinates of the mouse click on the window, which
            # includes a border around the label. To get the
            # coordinates of the label, use mapFrom() to extract
            # a QPoint object. 
            QPoint      = self.label1.mapFrom(self, event.pos())
            clicked_x   = QPoint.x()
            clicked_y   = QPoint.y()

            # Create a square range around the click event coordinates
            x1 = (clicked_x - 10)
            x2 = (clicked_x + 10)
            y1 = (clicked_y - 10)
            y2 = (clicked_y + 10)
            # Limit the range to the canvas area (stay within the canvas borders)
            if x1 < 0:
                x1 = 0
            if x2 > self.n_columns:
                x2 = self.n_columns
            if y1 < 0:
                y1 = 0
            if y2 > self.n_rows:
                y2 = self.n_rows

            # Loop over the square range objects in self.grid_data
            for x in range(x1, x2):
                for y in range(y1, y2):
                    # Update the data_point's DataPoint object in self.grid_data.
                    # Add 1 unit of water to the object's water_level.
                    self.datap = self.grid_data[x][y]
                    self.datap.water_level += 1
                    
                    # Update the data_point's color on the canvas by
                    # passing its x and y values to the 
                    # update_data_point_color(x, y) function. 
                    self.update_data_point_color(x,y)

                    # Add the current DataPoint object's coordinates to
                    # the self.water_data dictionary. Build the "key" part
                    # of the item by concatenating the string representation
                    # of x, plus a slash, plus the string representation of y.
                    # Use an empty string as the "value" part of the item.
                    key = str(x) + "/" + str(y)
                    value = ''
                    self.water_data[key] = value

            # Update the canvas after the square's data_point colors have been updated.
            self.update()

    # Plot the color of an individual data_point on the canvas.
    def update_data_point_color(self, x, y):
        # Retrieve the single data_point's water_level value from its       
        self.datap = self.grid_data[x][y]
        if self.datap.water_level < 1:
            self.painter = qtg.QPainter(self.label1.pixmap())
            self.pen = self.painter.pen()
            color = int(self.grid_data[x][y].base_color)
            self.pen.setColor(qtg.QColor(color,color,color))
            self.painter.setPen(self.pen)
            self.painter.drawPoint(x, y)
            self.painter.end()
        elif self.datap.water_level == 1:
            self.painter = qtg.QPainter(self.label1.pixmap())
            self.pen = self.painter.pen()
            self.pen.setColor(qtg.QColor(0,171,255))
            self.painter.setPen(self.pen)
            self.painter.drawPoint(x, y)
            self.painter.end()
        elif self.datap.water_level == 2:
            self.painter = qtg.QPainter(self.label1.pixmap())
            self.pen = self.painter.pen()
            self.pen.setColor(qtg.QColor(0,137,255))
            self.painter.setPen(self.pen)
            self.painter.drawPoint(x, y)
            self.painter.end()
        elif self.datap.water_level > 2:
            self.painter = qtg.QPainter(self.label1.pixmap())
            self.pen = self.painter.pen()
            self.pen.setColor(qtg.QColor(0,27,162))
            self.painter.setPen(self.pen)
            self.painter.drawPoint(x, y)
            self.painter.end()

    # Animate the flow of water on the canvas
    def animate(self):
        # Toggle controls visibility
        self.hideControls()
        self.repaint()
        self.color = []
        self.output = np.array([])
        self.dictcol = {}
        global rc

        # Outer-loop
        self.continue_animating = True
        while self.continue_animating == True:
            # Sprint-7 Step-11
            # Remove all water from the borders (in both 
            # self.grid_data and self.water_data)
            self.clear_borders()

            water_copy = []
            for i in self.water_data:
                water_copy.append(i)

            # Inner-loop
            # Create the inner-loop to process all data_points that still
            # contain water after the borders were cleared above. 
            for key in water_copy:
                # Extract the x and y values from "key" and convert them
                # to integers
                key = key.split('/')
                x = int(key[0])
                y = int(key[1])
                key = key[0] + '/' + key[1]

                # Find the neighbour with the lowest 
                # total-height (elevation + water_level).
                # Pass the x and y values of the currently processed object
                # to self.find_lowest_neighbour(x, y)
                low_x, low_y = self.find_lowest_neighbour(x, y)

                # Remove 1 unit of water from the currently processed 
                # DataPoint object's water_level in self.grid_data
                self.grid_data[x][y].water_level -= 1


                if self.grid_data[x][y].water_level < 1:
                    self.water_data.pop(key)

                # Add 1 unit of water to the lowest neighbour's DataPoint object in 
                # self.grid_data
                self.grid_data[low_x][low_y].water_level += 1

                # Add the lowest neighbour's DataPoint object's coordinates as a key 
                # to self.water_data 
                lowkey = str(low_x) + '/' + str(low_y)
                self.water_data[lowkey] = ''

                # Plot the new color of the current DataPoint object
                self.update_data_point_color(x, y)
                # Plot the new color of the neighbour's DataPoint object
                self.update_data_point_color(low_x, low_y)
            self.repaint()

            # Stop the animation when there is no more water on the 
            # canvas (when self.water_data is empty)
            if len(self.water_data) == 0:
                self.continue_animating = False

        # Toggle controls visibility
        self.showControls()


    def clear_borders(self):
        # Top border
        for k in range(0,self.n_rows):
            if self.grid_data[0][k].water_level > 0:
                self.grid_data[0][k].water_level = 0
                l = str(0) + '/' + str(k)
                self.water_data.pop(l)
                self.update_data_point_color(0,k)
        # Bottom border
        for k in range(0,self.n_rows):
            if self.grid_data[self.n_columns-1][k].water_level > 0:
                self.grid_data[self.n_columns-1][k].water_level = 0
                l = str(self.n_columns-1) + '/' + str(k)
                self.water_data.pop(l)
                self.update_data_point_color(self.n_columns-1,k)
        # Left border
        for i in range(0,self.n_columns):
            if self.grid_data[i][0].water_level > 0:
                self.grid_data[i][0].water_level = 0
                l = str(i) + '/' + str(0)
                self.water_data.pop(l)
                self.update_data_point_color(i,0)
        # Right border
        for i in range(0,self.n_columns):
            if self.grid_data[i][self.n_rows-1].water_level > 0:
                self.grid_data[i][self.n_rows-1].water_level = 0
                l = str(i) + '/' + str(self.n_rows-1)
                self.water_data.pop(l)
                self.update_data_point_color(i,self.n_rows-1)


    def find_lowest_neighbour(self, x, y):
        # Record the currently processed point's total-height
        #                   and coordinates
        lowest_height   = float(self.grid_data[x][y].elevation) + self.grid_data[x][y].water_level
        low_x           = x
        low_y           = y
        # Test neighbour - Top left
        if (float(self.grid_data[x-1][y-1].elevation) + self.grid_data[x-1][y-1].water_level) < lowest_height:
            low_x = x-1
            low_y = y-1
            lowest_height = (float(self.grid_data[x-1][y-1].elevation) + self.grid_data[x-1][y-1].water_level)
        # Test neighbour - Top
        if (float(self.grid_data[x-1][y].elevation) + self.grid_data[x-1][y].water_level) < lowest_height:
            low_x = x-1
            low_y = y
            lowest_height = (float(self.grid_data[x-1][y].elevation) + self.grid_data[x-1][y].water_level)
        # Test neighbour - Top Right
        if (float(self.grid_data[x-1][y+1].elevation) + self.grid_data[x-1][y+1].water_level) < lowest_height:
            low_x = x-1
            low_y = y+1
            lowest_height = (float(self.grid_data[x-1][y+1].elevation) + self.grid_data[x-1][y+1].water_level)
        # Test neighbour - Left
        if (float(self.grid_data[x][y-1].elevation) + self.grid_data[x][y-1].water_level) < lowest_height:
            low_x = x
            low_y = y-1
            lowest_height = (float(self.grid_data[x][y-1].elevation) + self.grid_data[x][y-1].water_level)
        # Test neighbour - Right
        if (float(self.grid_data[x][y+1].elevation) + self.grid_data[x][y+1].water_level) < lowest_height:
            low_x = x
            low_y = y+1
            lowest_height = (float(self.grid_data[x][y+1].elevation) + self.grid_data[x][y+1].water_level)
        # Test neighbour - Left bottom
        if (float(self.grid_data[x+1][y-1].elevation) + self.grid_data[x+1][y-1].water_level) < lowest_height:
            low_x = x+1
            low_y = y-1
            lowest_height = (float(self.grid_data[x+1][y-1].elevation) + self.grid_data[x+1][y-1].water_level)
        # Test neighbour - Bottom
        if (float(self.grid_data[x+1][y].elevation) + self.grid_data[x+1][y].water_level) < lowest_height:
            low_x = x+1
            low_y = y
            lowest_height = (float(self.grid_data[x+1][y].elevation) + self.grid_data[x+1][y].water_level)
        # Test neighbour - Right bottom
        if (float(self.grid_data[x+1][y+1].elevation) + self.grid_data[x+1][y+1].water_level) < lowest_height:
            low_x = x+1
            low_y = y+1
            lowest_height = (float(self.grid_data[x+1][y+1].elevation) + self.grid_data[x+1][y+1].water_level)
        # Return the coordinates of object with the lowest total-height
        return(low_x, low_y)

    # *****************************************************
    # ****** This is the end of the MainWindow class ******
    # *****************************************************

class DataPoint():
    def __init__(self, elevation, color):
        self.elevation      = elevation     # Must be float to cater for data format
        self.base_color     = color
        self.water_level    = 0.0           # Make it a float to simplify calculations that include the elevation

    # ****************************************************
    # ****** This is the end of the DataPoint class ******
    # ****************************************************

if __name__ == '__main__':
    app = qtw.QApplication(sys.argv)
    # Create a mainWindow object
    mw = mainWindow()
    sys.exit(app.exec())