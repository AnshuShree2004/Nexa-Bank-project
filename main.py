import json
import random
import string
from pathlib import Path


class Bank:
    database = 'data.json'
    data = []

    try:
        if Path(database).exists():
         with open(database) as fs:
            data = json.loads(fs.read())
        else:
           print("no such file exists")
    except Exception as err:
        print(f"an exception occurred as {err}")    
    
    @classmethod
    def __update(cls):
       with open(cls.database, 'w') as fs:
          fs.write(json.dumps(Bank.data))


    @classmethod   
    def __accountgenerate(cls):
       alpha = random.choices(string.ascii_letters, k=3)
       num = random.choices(string.digits, k=3)
       spchar =  random.choices("!@#$%^&*", k = 1)
       id = alpha + num + spchar
       random.shuffle(id)
       return "".join(id)

    def createAccount(self):
        info = {
           "Name": input("tell your name: "),
           "Age": int(input("tell your age: ")),
           "Email":input("tell your email: "),
           "Pin": int(input("tell your 4 number pin: ")),
           "AccNo": Bank.__accountgenerate(),
           "Balance": 0
        }
        if info['Age'] < 18 or len(str(info['Pin'])) != 4:
           print("Sorry! You cannot create an account")
        else:
           print("Account has been created succesfully")
           for i in info:
              print(f"{i} : {info[i]}")
           print("please note down your account number")  
           Bank.data.append(info)
           Bank.__update()

    def depositMoney(self):
       acc_no = input("please tell your account  number: ")
       pin = int(input("please tell your pin "))
       userdata = [i for i in Bank.data if i['AccNo']==acc_no and i['Pin']== pin]
       
       if userdata == False:
          print("sorry no data found")
       else:
          amount = int(input("how much you want to deposit:"))
          if amount > 10000 or amount < 0:
             print("sorry the amount is too much. You can deposit above 0 and below 10000")
          else:
             userdata[0]['Balance'] += amount
             Bank.__update()
             print("amount deposited successfully")

    def WithdrawMoney(self):
          acc_no = input("please tell your account  number: ")
          pin = int(input("please tell your pin"))
          userdata = [i for i in Bank.data if i['AccNo']==acc_no and i['Pin']== pin]
          if userdata == False:
             print("sorry no data found")
          else:
             amount = int(input("how much you want to withdraw:"))
             if userdata[0]['Balance'] < amount:
                print("sorry you don't have that much money.")
             else:
                userdata[0]['Balance'] -= amount
                Bank.__update()
                print("amount withdrawn successfully")

    def showdetails(self):
       
       acc_no = input("please tell your account  number: ")
       pin = int(input("please tell your pin "))

       userdata = [i for i in Bank.data if i['AccNo']==acc_no and i['Pin']== pin]
       print("you information are \n\n\n")
       for i in userdata[0]:
          print(f"{i} : {userdata[0][i]}")

    def updatedetails(self):
        acc_no = input("please tell your account  number: ")
        pin = int(input("please tell your pin "))
       
        userdata = [i for i in Bank.data if i['AccNo']==acc_no and i['Pin']== pin]

        if userdata == False:
           print("no such user found")
        else:
           print("you cannot change age, account number and balance")
           print("Fill the details for change or leave it empty if no change")
           newdata = {
              "name": input("please tell you name or press enter: "),
              "email": input("please tell you email or press enter to skip: "),
               "pin": input("please tell you pin or press enter to skip: ")
           }

           if newdata["name"] == "":
               newdata["name"] = userdata[0]["Name"]
           if newdata["email"] == "":
               newdata["email"] = userdata[0]["Email"]
           if newdata["pin"] == "":
               newdata["pin"] = userdata[0]["Pin"]
           newdata['age'] = userdata[0]['Age']
           newdata['account_number'] = userdata[0]['AccountNumber']
           newdata['balance'] = userdata[0]['Balance']

           if type(newdata['pin']) == str:
              newdata['pin'] = int(newdata['pin'])

           for i in newdata:
              if newdata[i] == userdata[0][i]:
                 continue
              else:
                 userdata[0][i] = newdata[i]
           Bank.__update()
           print("your details has been updated successfully")


    def deleteAccount(self):
       acc_no = input("please tell your account  number: ")
       pin = int(input("please tell your pin "))
              
       userdata = [i for i in Bank.data if i['AccNo']==acc_no and i['Pin']== pin]
       if userdata == False:
          print("no such user  found")
       else:
          check = input("are you sure you want to delete your account? (y/n): ")
          if check == 'n' or check == 'N':
             print("your account has not been deleted")
          else:
             index = Bank.data.index(userdata[0])
             Bank.data.pop(index)
             print("your account has been deleted successfully")
             Bank.__update()


print("press 1 for for creating an account")
print("press 2 for depositing the money in the bank")
print("press 3 for withdrawing the money from the bank")
print("press 4 for details")
print("press 5 for updating the details")
print("press 6 for deleting your account")

check = int(input("tell your response : "))

user = Bank()

if check == 1:
    user.createAccount()
if check == 2:
   user.depositMoney()   
if check == 3:
   user.WithdrawMoney() 
if check == 4:
   user.showdetails() 
if check == 5:
   user.updatedetails() 
if check == 6:
   user.deleteAccount()