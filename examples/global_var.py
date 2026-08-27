global_var = 100

def modify():
    global global_var
    global_var = 200

modify()
print(global_var)
