import tkinter as tk
from tkinter import ttk

def install(root,style):
    images=[]
    def image(color):
        im=tk.PhotoImage(master=root,width=24,height=24)
        for y in range(24):
            for x in range(24):
                dx=max(7-x,0,x-16);dy=max(7-y,0,y-16)
                if dx*dx+dy*dy<=49:im.put(color,(x,y))
        images.append(im);return im
    for name,base,hover in [('Round','#243440','#087e72'),('Danger','#a82e42','#c63b50')]:
        a,b,c=map(image,(base,hover,'#35414a'))
        style.element_create(name+'.surface','image',a,('disabled',c),('active',b),border=8,sticky='nsew')
        style.layout(name+'.TButton',[(name+'.surface',{'sticky':'nsew','children':[('Button.padding',{'sticky':'nsew','children':[('Button.label',{'sticky':'nsew'})]})]})])
        style.configure(name+'.TButton',padding=(10,7),foreground='#f2cbd1' if name=='Danger' else '#a8bac9')
    style.layout('TButton',style.layout('Round.TButton'))
    a=image('#223852');style.element_create('Round.field','image',a,border=8,sticky='nsew')
    style.layout('TCombobox',[('Round.field',{'sticky':'nsew','children':[('Combobox.downarrow',{'side':'right','sticky':'ns'}),('Combobox.padding',{'expand':1,'sticky':'nsew','children':[('Combobox.textarea',{'sticky':'nsew'})]})]})])
    style.configure('TCombobox',padding=5)
    root._rounded_images=images
